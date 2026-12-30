import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from openai import OpenAIError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import Interval, cast, func, literal, select
from typing import Literal


from app.ai.agent import generate_conversation_title
from app.ai.config import DAILY_TOKEN_LIMIT
from app.auth.dependencies import get_current_user, get_owner
from app.chat.limits import check_rate_limit, tokens_used_today
from app.database import get_db
from app.users.models import User
from app.conversations.models import Conversation
from app.messages.models import Message


router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
)
logger = logging.getLogger(__name__)


@router.get("/mine")
async def list_my_conversations(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            SELECT id, title, title_generated, created_at, updated_at FROM conversations
            WHERE user_id = :user_id
            ORDER BY updated_at DESC, id DESC
            LIMIT :limit OFFSET :offset
        """),
        {"user_id": user.id, "limit": limit, "offset": offset},
    )
    return [row._mapping for row in result.fetchall()]


@router.get("/mine/{conversation_id}/messages")
async def get_my_conversation_messages(
    conversation_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("SELECT id FROM conversations WHERE id = :id AND user_id = :user_id"),
        {"id": conversation_id, "user_id": user.id},
    )
    if result.first() is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    result = await db.execute(
        text("SELECT id, role, content FROM messages WHERE conversation_id = :id ORDER BY id"),
        {"id": conversation_id},
    )
    return [row._mapping for row in result.fetchall()]


@router.post("/mine/{conversation_id}/title")
async def create_my_conversation_title(
    conversation_id: int,
    request: Request,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await check_rate_limit(request.app.state.redis, f"title:user:{user.id}")
    result = await db.execute(
        text("""
            SELECT title, title_generated FROM conversations
            WHERE id = :id AND user_id = :user_id FOR UPDATE
        """),
        {"id": conversation_id, "user_id": user.id},
    )
    conversation = result.first()
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conversation.title_generated:
        return {"title": conversation.title}
    if await tokens_used_today(db) >= DAILY_TOKEN_LIMIT:
        raise HTTPException(status_code=503, detail="Title generation is temporarily unavailable")
    result = await db.execute(
        text("""
            SELECT id, content FROM messages
            WHERE conversation_id = :id AND role = 'user' ORDER BY id LIMIT 1
        """),
        {"id": conversation_id},
    )
    message = result.first()
    if message is None:
        raise HTTPException(status_code=400, detail="Conversation has no messages")
    try:
        title, prompt_tokens, completion_tokens = await generate_conversation_title(message.content)
    except (OpenAIError, ValueError, IndexError) as error:
        logger.warning("Conversation title generation failed (%s)", type(error).__name__)
        raise HTTPException(status_code=502, detail="Could not generate conversation title")
    await db.execute(
        text("""
            UPDATE conversations SET title = :title, title_generated = true,
                title_generated_at = CURRENT_TIMESTAMP, title_prompt_tokens = :prompt_tokens,
                title_completion_tokens = :completion_tokens
            WHERE id = :id
        """),
        {"title": title, "id": conversation_id, "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
    )
    await db.commit()
    return {"title": title}


@router.get("/", dependencies=[Depends(get_owner)])
async def list_conversations(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    conversation_id: int | None = Query(default=None, ge=1, le=9223372036854775807),
    user_id: int | None = Query(default=None, ge=1, le=9223372036854775807),
    visitor_id: int | None = Query(default=None, ge=1, le=9223372036854775807),
    category: Literal["registered", "visitor", "other"] | None = None,
    db: AsyncSession = Depends(get_db),
):
    filters = []
    params: dict[str, int] = {"limit": limit, "offset": offset}
    for field, value in (("id", conversation_id), ("user_id", user_id), ("visitor_id", visitor_id)):
        if value is not None:
            filters.append(f"c.{field} = :{field}")
            params[field] = value
    if category == "registered":
        filters.append("c.user_id IS NOT NULL")
    elif category == "visitor":
        filters.append("c.user_id IS NULL AND c.visitor_id IS NOT NULL")
    elif category == "other":
        filters.append("c.user_id IS NULL AND c.visitor_id IS NULL")
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    result = await db.execute(
        text(f"""
            SELECT c.id, c.user_id, c.visitor_id, c.title, c.summary, c.created_at, c.updated_at,
                   COALESCE(u.full_name, v.full_name) AS full_name,
                   COALESCE(u.company, v.company) AS company
            FROM conversations c
            LEFT JOIN users u ON u.id = c.user_id
            LEFT JOIN visitors v ON v.id = c.visitor_id
            {where}
            ORDER BY c.updated_at DESC, c.id DESC
            LIMIT :limit OFFSET :offset
        """),
        params,
    )
    return [row._mapping for row in result.fetchall()]


# new conversations created by day, week, month
@router.get("/analytics", dependencies=[Depends(get_owner)])
async def get_new_conversations(
    range: Literal["day", "week", "month"] = "day",
    db: AsyncSession = Depends(get_db),
):
    unit = literal(range, literal_execute=True)  # safe: Literal limits the values
    period = func.date_trunc(unit, Conversation.created_at)
    start = func.date_trunc(unit, func.now()) - cast(literal(f"11 {range}", literal_execute=True), Interval)

    result = await db.execute(
        select(period.label("period"), func.count().label("total"))
        .where(Conversation.created_at >= start)
        .group_by(period)
        .order_by(period)
    )
    return [{"date": row.period.strftime("%Y-%m-%d"), "count": row.total} for row in result.fetchall()]

@router.get("/analytics/messages-per-conversation", dependencies=[Depends(get_owner)])
async def messages_per_conversation(db: AsyncSession = Depends(get_db)):
    query = (
        select(
            Conversation.id.label("conversation_id"),
            func.count(Message.id).label("count"),
        )
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .group_by(Conversation.id, Conversation.created_at)
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        .limit(20)
    )

    result = await db.execute(query)
    return [
        {"conversation_id": str(row.conversation_id), "count": row.count}
        for row in result.fetchall()
    ]


@router.get("/{conversation_id}", dependencies=[Depends(get_owner)])
async def get_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        text("""
            SELECT id, user_id, title, summary, created_at, updated_at
            FROM conversations
            WHERE id = :conversation_id
        """),
        {"conversation_id": conversation_id},
    )
    conversation = result.first()
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation._mapping


@router.delete("/{conversation_id}", dependencies=[Depends(get_owner)])
async def delete_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Conversation.id).where(Conversation.id == conversation_id).with_for_update()
    )
    if result.first() is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    try:
        params = {"id": conversation_id}
        await db.execute(text("DELETE FROM messages WHERE conversation_id = :id"), params)
        await db.execute(text("DELETE FROM conversations WHERE id = :id"), params)
        await db.commit()
    except Exception:
        await db.rollback()
        logger.exception("Could not delete conversation")
        raise
    return {"message": "Conversation deleted successfully"}


