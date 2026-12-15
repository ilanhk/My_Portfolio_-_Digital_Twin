from app.database import get_db
from app.users.models import User
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import get_current_user, get_owner
from app.users.schemas import UserResponse, UserUpdate

router = APIRouter(
  prefix="/users",
  tags=["users"],
)

# Get Users
@router.get("/", dependencies=[Depends(get_owner)])
async def get_all_users(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("SELECT id, email, full_name, company, job_title, hiring_for, notes, role FROM users")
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
    for field, value in user.model_dump(exclude_unset=True).items():
        setattr(current_user, field, value)
    await db.commit()
    return UserResponse.model_validate(current_user, from_attributes=True)

# Delete User
@router.delete("/{user_id}", dependencies=[Depends(get_owner)])
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text("SELECT * FROM users WHERE id = :user_id"),
        {"user_id": user_id}
    )
    existing_user = result.first()
    if existing_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    await db.execute(
        text("DELETE FROM users WHERE id = :user_id"),
        {"user_id": user_id}
    )
    await db.commit()
    return {"message": "User deleted successfully"}