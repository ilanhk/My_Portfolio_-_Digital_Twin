from app.database import get_db
from app.users.models import User
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.concurrency import run_in_threadpool
from resend.exceptions import ResendError
import hashlib
import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth.dependencies import get_current_user, get_owner
from app.auth.utils.security import generate_email_verification_token, password_hasher
from app.emails.sendemail import send_email_verification_email
from app.users.schemas import UserResponse, UserUpdate

logger = logging.getLogger(__name__)
router = APIRouter(
  prefix="/users",
  tags=["users"],
)

# Get Users
@router.get("/", dependencies=[Depends(get_owner)])
async def get_all_users(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    search: str | None = Query(default=None, max_length=200),
    id: int | None = Query(default=None, ge=1),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    params: dict[str, int | str] = {"limit": limit, "offset": offset}
    if search:
        filters.append("LOWER(full_name) LIKE LOWER(:search) ESCAPE '!'")
        params["search"] = "%" + search.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
    if id is not None:
        filters.append("id = :id")
        params["id"] = id
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    result = await db.execute(
        text(f"""
            SELECT id, email, full_name, company, job_title, hiring_for, notes, role
            FROM users {where} ORDER BY id LIMIT :limit OFFSET :offset
        """),
        params,
    )
    return [row._mapping for row in result.fetchall()]
  
# Get Current User
@router.get("/me", response_model=UserResponse , dependencies=[Depends(get_current_user)])
async def get_me(user: User = Depends(get_current_user)):
    return UserResponse.model_validate(user, from_attributes=True)


# Get User by ID
@router.get("/{user_id}", response_model=UserResponse, dependencies=[Depends(get_current_user)])
async def get_user_by_id(user_id: int, current_user=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if user_id != current_user.id:
        raise HTTPException(status_code=404, detail="User not found")
    result = await db.execute(
        text("""
            SELECT id, email, full_name, company, job_title, hiring_for, notes, role
            FROM users
            WHERE id = :user_id
        """),
        {"user_id": user_id}
    )
    user = result.first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user._mapping
  
  
# Update User
@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user_id != current_user.id:
        raise HTTPException(status_code=404, detail="User not found")
    fields = user.model_dump(exclude_unset=True)
    email = fields.pop("email", None)
    current_password = fields.pop("current_password", None)
    if email and email.lower() != current_user.email.lower():
        if not current_password or not await run_in_threadpool(
            password_hasher.verify, current_password, current_user.password_hash
        ):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        await db.execute(select(User.id).where(User.id == current_user.id).with_for_update())
        existing = await db.scalar(
            select(User.id).where(func.lower(User.email) == email.lower(), User.id != current_user.id)
        )
        if existing is not None:
            raise HTTPException(status_code=409, detail="Email already registered")
        token = generate_email_verification_token()
        await db.execute(
            text("DELETE FROM verification_tokens WHERE user_id = :user_id AND purpose = 'change_email'"),
            {"user_id": current_user.id},
        )
        await db.execute(
            text("""
                INSERT INTO verification_tokens (user_id, email, purpose, token_hash, expires_at)
                VALUES (:user_id, :email, 'change_email', :token_hash, CURRENT_TIMESTAMP + INTERVAL '1 hour')
            """),
            {"user_id": current_user.id, "email": email, "token_hash": hashlib.sha256(token.encode()).hexdigest()},
        )
        try:
            await send_email_verification_email(email, token)
        except (ResendError, RuntimeError):
            logger.exception("Could not send email change verification")
            await db.rollback()
            raise HTTPException(status_code=502, detail="Could not send verification email. Please try again.")
    for field, value in fields.items():
        setattr(current_user, field, value)
    await db.commit()
    return UserResponse.model_validate(current_user, from_attributes=True)

# Delete User
@router.delete("/{user_id}", dependencies=[Depends(get_owner)])
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(User.id).where(User.id == user_id).with_for_update()
    )
    if result.first() is None:
        raise HTTPException(status_code=404, detail="User not found")
    try:
        params = {"user_id": user_id}
        await db.execute(
            text("""
                DELETE FROM messages
                WHERE user_id = :user_id
                   OR conversation_id IN (SELECT id FROM conversations WHERE user_id = :user_id)
            """),
            params,
        )
        await db.execute(text("DELETE FROM conversations WHERE user_id = :user_id"), params)
        await db.execute(text("DELETE FROM verification_tokens WHERE user_id = :user_id"), params)
        await db.execute(text("DELETE FROM login_challenges WHERE user_id = :user_id"), params)
        await db.execute(text("DELETE FROM users WHERE id = :user_id"), params)
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23503":
            logger.exception("Could not delete user because related records remain")
            raise HTTPException(status_code=409, detail="User could not be deleted because related records remain") from exc
        raise
    return {"message": "User deleted successfully"}


# # Get User Traffic per day, week , month 
# from typing import Literal

# # assumes this router is mounted at /api/analytics
# @router.get("/traffic", dependencies=[Depends(get_owner)])
# async def get_user_traffic(
#     range: Literal["day", "week", "month"] = "day",
#     db: AsyncSession = Depends(get_db),
# ):
#     result = await db.execute(
#         text("""
#             SELECT date_trunc(CAST(:unit AS text), s.visited_at) AS period,
#                    COUNT(DISTINCT COALESCE(CAST(v.user_id AS text), CAST(v.id AS text))) AS count
#             FROM visits s
#             JOIN visitors v ON v.id = s.visitor_id
#             WHERE s.visited_at >= date_trunc(CAST(:unit AS text), now())
#                   - CAST('11 ' || CAST(:unit AS text) AS interval)
#             GROUP BY period
#             ORDER BY period
#         """),
#         {"unit": range},
#     )
#     return [{"date": row.period.strftime("%Y-%m-%d"), "count": row.count} for row in result.fetchall()]