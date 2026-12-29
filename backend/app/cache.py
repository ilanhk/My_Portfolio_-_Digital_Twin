import json
import logging
from uuid import uuid4

from fastapi.encoders import jsonable_encoder
from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 60
async def read_cache(redis: Redis, key: str, expected_type: type, feature_name: str) -> tuple[str | None, object | None]:
    generation_key = f"{feature_name}:cache:generation"
    try:
        generation = await redis.get(generation_key)
        if generation is None:
            candidate = uuid4().hex
            if await redis.set(generation_key, candidate, nx=True):
                generation = candidate
            else:
                generation = await redis.get(generation_key)
        if generation is None:
            logger.warning(f"{feature_name} cache generation unavailable; using database")
            return None, None
        cached = await redis.get(f"{feature_name}:cache:{generation}:{key}")
    except RedisError:
        logger.warning(f"{feature_name} cache unavailable; using database", exc_info=True)
        return None, None

    if cached is None:
        return generation, None
    try:
        value = json.loads(cached)
    except (ValueError, TypeError):
        logger.warning(f"Invalid {feature_name} cache entry; using database")
        return generation, None
    if not isinstance(value, expected_type):
        logger.warning(f"Unexpected {feature_name} cache entry type; using database")
        return generation, None
    return generation, value


async def write_cache(redis: Redis, generation: str | None, key: str, value: object, feature_name: str) -> None:
    if generation is None:
        return
    encoded = json.dumps(jsonable_encoder(value))
    try:
        await redis.set(
            f"{feature_name}:cache:{generation}:{key}",
            encoded,
            ex=CACHE_TTL_SECONDS,
        )
    except RedisError:
        logger.warning(f"Could not cache {feature_name} data", exc_info=True)


async def invalidate_cache(redis: Redis, feature_name: str) -> None:
    try:
        await redis.set(f"{feature_name}:cache:generation", uuid4().hex)
    except RedisError:
        logger.warning(f"Could not invalidate {feature_name} cache; entries may remain stale until expiration", exc_info=True)
