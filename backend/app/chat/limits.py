import logging
from uuid import uuid4

from fastapi import HTTPException
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.messages.models import Message

GUEST_MAX_MESSAGES = 30
USER_MAX_MESSAGES = 100
logger = logging.getLogger(__name__)

RATE_LIMIT_PER_MINUTE = 10

RATE_LIMIT_SCRIPT = """
local now_parts = redis.call('TIME')
local now = now_parts[1] * 1000 + math.floor(now_parts[2] / 1000)
local cutoff = now - 60000

redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', '(' .. cutoff)

if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[1]) then
    return 0
end

redis.call('ZADD', KEYS[1], now, ARGV[2])
redis.call('PEXPIRE', KEYS[1], 60001)
return 1
"""


async def check_rate_limit(redis: Redis, key: str) -> None:
    try:
        allowed = await redis.eval(
            RATE_LIMIT_SCRIPT,
            1,
            f"rate_limit:{key}",
            RATE_LIMIT_PER_MINUTE,
            uuid4().hex,
        )
    except RedisError as exc:
        logger.exception("Rate limiter unavailable")
        raise HTTPException(
            status_code=503,
            detail="Service temporarily unavailable. Please try again.",
        ) from exc

    if not allowed:
        raise HTTPException(status_code=429, detail="Too many messages, slow down")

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
