import hashlib
import secrets

from fastapi import HTTPException, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.chat.schemas import ChatRequest
from app.conversations.models import Conversation
from app.users.models import User

GUEST_COOKIE = "guest_token"
GUEST_COOKIE_MAX_AGE = 60 * 60 * 24 * 30


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def get_conversation(
    db: AsyncSession,
    body: ChatRequest,
    user: User | None,
    guest_token: str | None,
    response: Response,
) -> tuple[Conversation, bool]:
    """Find the caller's conversation or create one. Returns (conversation, is_new)."""
    if user is not None:
        if body.conversation_id is None:
            conversation = Conversation(user_id=user.id, title=body.message[:80])
            db.add(conversation)
            await db.flush()
            return conversation, True
        conversation = await db.scalar(
            select(Conversation).where(
                Conversation.id == body.conversation_id,
                Conversation.user_id == user.id,
            )
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation, False

    if body.conversation_id is not None:
        raise HTTPException(status_code=403, detail="Guests cannot choose a conversation")

    if guest_token:
        conversation = await db.scalar(
            select(Conversation).where(
                Conversation.guest_token_hash == hash_token(guest_token)
            )
        )
        if conversation is not None:
            return conversation, False

    token = secrets.token_urlsafe(32)
    conversation = Conversation(guest_token_hash=hash_token(token), title=body.message[:80])
    db.add(conversation)
    await db.flush()
    response.set_cookie(
        key=GUEST_COOKIE,
        value=token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=GUEST_COOKIE_MAX_AGE,
        path="/",
    )
    return conversation, True
