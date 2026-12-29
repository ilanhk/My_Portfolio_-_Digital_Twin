import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.auth import auth
from app.auth.browser_security import install_browser_security, trusted_origins_from_env
from app.database import SessionLocal
from app.users import users
from app.messages import messages
from app.projects import projects
from app.chat import chat
from app.conversations import conversations
from app.visitors import visitors
from app.unknown_questions import unknown_questions


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = Redis.from_url(
        os.environ["REDIS_URL"],
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )
    try:
        yield
    finally:
        await app.state.redis.aclose()


app = FastAPI(title="My Digital Twin API", lifespan=lifespan)


# Uvicorn does not configure application loggers, so INFO lines would be dropped
logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s %(message)s")
logging.getLogger("app").setLevel(logging.INFO)
logger = logging.getLogger(__name__)

install_browser_security(app, trusted_origins_from_env())

app.include_router(auth.router)
app.include_router(users.router)
# conversations router disabled: stale (expects a Pydantic body) and unauthenticated
app.include_router(messages.router)
app.include_router(projects.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(visitors.router)
app.include_router(unknown_questions.router)

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/ready")
async def readiness_check(request: Request):
    try:
        async with SessionLocal() as db:
            await asyncio.wait_for(db.execute(text("SELECT 1")), timeout=3)
        if not await asyncio.wait_for(request.app.state.redis.ping(), timeout=3):
            logger.warning("Readiness check failed (Redis ping returned false)")
            raise HTTPException(status_code=503, detail="Dependencies unavailable")
    except (SQLAlchemyError, RedisError, asyncio.TimeoutError) as exc:
        logger.warning("Readiness check failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Dependencies unavailable") from exc
    return {"status": "ready"}
