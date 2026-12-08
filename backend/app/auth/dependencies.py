import jwt
from fastapi import Cookie, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.utils.security import SECRET_KEY
from app.database import get_db
from app.users.models import User



async def get_current_user(
    access_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    error = HTTPException(status_code=401, detail="Not authenticated")

    if not access_token:
        raise error

    try:
        claims = jwt.decode(
            access_token,
            SECRET_KEY,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        raise error

    subject = claims.get("sub")
    if (
        not isinstance(subject, str)
        or not subject.isascii()
        or not subject.isdecimal()
        or len(subject) > 19
    ):
        raise error

    user_id = int(subject)
    if not 1 <= user_id <= 9223372036854775807:
        raise error

    user = await db.get(User, user_id)
    if user is None or not user.email_verified:
        raise error

    return user


async def get_optional_user(
    access_token: str | None = Cookie(default=None),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """Return the signed-in user, or None for guests."""
    try:
        return await get_current_user(access_token, db)
    except HTTPException:
        return None
    

async def get_owner(user: User = Depends(get_current_user)) -> User:
    if user.role != "owner":
        raise HTTPException(status_code=403, detail="Owner access required")
    return user
