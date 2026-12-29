import json
import logging
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.agent import chat
from app.ai.config import DAILY_TOKEN_LIMIT, MAX_HISTORY_MESSAGES
from app.ai.context import ToolContext
from app.auth.dependencies import get_optional_user
from app.chat.guests import get_conversation
from app.chat.limits import (
    GUEST_MAX_MESSAGES,
    USER_MAX_MESSAGES,
    check_rate_limit,
    tokens_used_today,
)
from app.chat.schemas import ChatRequest, ChatResponse
from app.database import get_db
from app.messages.models import Message
from app.users.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


def log_chat_turn(conversation_id: int, started: float, **fields) -> None:
    """One structured line per turn. Never include message text or contact details."""
    record = {
        "conversation_id": conversation_id,
        "latency_ms": round((time.perf_counter() - started) * 1000),
        **fields,
    }
    logger.info("chat_turn %s", json.dumps(record))


@router.post("", response_model=ChatResponse)
async def send_message(
    body: ChatRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_optional_user),
    guest_token: str | None = Cookie(default=None),
):
    client_ip = request.client.host if request.client else "unknown"
    await check_rate_limit(request.app.state.redis, f"ip:{client_ip}")

    if await tokens_used_today(db) >= DAILY_TOKEN_LIMIT:
        raise HTTPException(
            status_code=503,
            detail="The assistant is unavailable right now, please email me instead",
        )

    conversation, is_new = await get_conversation(db, body, user, guest_token, response)
    await check_rate_limit(request.app.state.redis, f"conversation:{conversation.id}")

    history: list[dict] = []
    if not is_new:
        limit = USER_MAX_MESSAGES if user else GUEST_MAX_MESSAGES
        count = await db.scalar(
            select(func.count(Message.id)).where(Message.conversation_id == conversation.id)
        )
        if count >= limit:
            raise HTTPException(status_code=429, detail="Conversation message limit reached")

        rows = await db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.id.desc())
            .limit(MAX_HISTORY_MESSAGES)
        )
        history = [{"role": m.role, "content": m.content} for m in reversed(rows.all())]

    user_id = user.id if user else None
    db.add(
        Message(
            conversation_id=conversation.id,
            role="user",
            content=body.message,
        )
    )
    conversation.updated_at = datetime.now(timezone.utc)
    await db.commit()

    ctx = ToolContext(
        db=db,
        conversation_id=conversation.id,
        user_id=user_id,
        consent_to_save=body.consent_to_save,
    )
    started = time.perf_counter()
    try:
        result = await chat(body.message, history, ctx)
    except Exception as error:
        logger.exception("Chat failed")
        log_chat_turn(
            conversation.id, started, status="error", error_type=type(error).__name__
        )
        await db.rollback()
        raise HTTPException(status_code=502, detail="The assistant failed to respond")

    db.add(
        Message(
            conversation_id=conversation.id,
            role="assistant",
            content=result.reply,
            prompt_tokens=result.prompt_tokens,
            completion_tokens=result.completion_tokens,
        )
    )
    await db.commit()
    log_chat_turn(
        conversation.id,
        started,
        status="ok",
        tools_called=result.tools_called,
        prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
    )

    return ChatResponse(reply=result.reply, conversation_id=conversation.id, is_new=is_new)
