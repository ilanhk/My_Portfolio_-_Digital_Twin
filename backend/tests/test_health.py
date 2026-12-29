import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import HTTPException
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.exc import OperationalError

from app.main import readiness_check


class ReadinessTests(unittest.IsolatedAsyncioTestCase):
    async def test_ready_when_database_and_redis_respond(self):
        db = SimpleNamespace(execute=AsyncMock())
        session = MagicMock()
        session.__aenter__ = AsyncMock(return_value=db)
        session.__aexit__ = AsyncMock(return_value=False)
        redis = SimpleNamespace(ping=AsyncMock(return_value=True))
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(redis=redis)))

        with patch("app.main.SessionLocal", return_value=session):
            self.assertEqual(await readiness_check(request), {"status": "ready"})
        db.execute.assert_awaited_once()
        redis.ping.assert_awaited_once()

    async def test_dependency_failures_return_service_unavailable(self):
        for db_error, redis_error in (
            (OperationalError("SELECT 1", {}, Exception()), None),
            (None, RedisConnectionError("offline")),
            (asyncio.TimeoutError(), None),
        ):
            with self.subTest(db_error=db_error, redis_error=redis_error):
                db = SimpleNamespace(execute=AsyncMock(side_effect=db_error))
                session = MagicMock()
                session.__aenter__ = AsyncMock(return_value=db)
                session.__aexit__ = AsyncMock(return_value=False)
                redis = SimpleNamespace(ping=AsyncMock(side_effect=redis_error, return_value=True))
                request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(redis=redis)))
                with patch("app.main.SessionLocal", return_value=session):
                    with self.assertRaises(HTTPException) as raised:
                        await readiness_check(request)
                self.assertEqual(raised.exception.status_code, 503)
