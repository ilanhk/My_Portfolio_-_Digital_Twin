import time
from collections import defaultdict, deque

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.messages.models import Message

GUEST_MAX_MESSAGES = 30
USER_MAX_MESSAGES = 100
RATE_LIMIT_PER_MINUTE = 10

# In-memory and per-process; use a shared store such as Redis if you run several workers
_recent_requests: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(key: str) -> None:
    now = time.monotonic()
    window = _recent_requests[key]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= RATE_LIMIT_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Too many messages, slow down")
    window.append(now)


async def tokens_used_today(db: AsyncSession) -> int:
    total = await db.scalar(
        select(
            func.coalesce(
                func.sum(
                    func.coalesce(Message.prompt_tokens, 0)
                    + func.coalesce(Message.completion_tokens, 0)
                ),
                0,
            )
        ).where(Message.created_at >= func.date_trunc("day", func.now()))
    )
    title_total = await db.scalar(text("""
        SELECT COALESCE(SUM(COALESCE(title_prompt_tokens, 0) + COALESCE(title_completion_tokens, 0)), 0)
        FROM conversations
        WHERE title_generated_at >= date_trunc('day', CURRENT_TIMESTAMP)
    """))
    return int(total) + int(title_total)
