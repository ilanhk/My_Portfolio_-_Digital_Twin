import asyncio
import json
import os
import socket
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from fastapi import HTTPException, Response
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff

from app.chat import limits as limits_module
from app.chat.guests import get_conversation, hash_token
from app.chat.limits import check_rate_limit
from app.chat.schemas import ChatRequest


def make_db(found=None):
    db = Mock()
    db.scalar = AsyncMock(return_value=found)
    db.add = Mock()
    db.flush = AsyncMock()
    return db


def make_request():
    return SimpleNamespace(
        client=SimpleNamespace(host="127.0.0.1"),
        app=SimpleNamespace(state=SimpleNamespace(redis=object())),
    )


class GuestConversationTests(unittest.IsolatedAsyncioTestCase):
    async def test_new_guest_gets_hashed_token_and_httponly_cookie(self):
        db, response = make_db(), Response()

        conversation, is_new = await get_conversation(
            db, ChatRequest(message="hi"), None, None, response
        )

        cookie = response.headers["set-cookie"]
        token = cookie.split("guest_token=")[1].split(";")[0]
        self.assertTrue(is_new)
        self.assertIsNone(conversation.user_id)
        self.assertEqual(conversation.guest_token_hash, hash_token(token))
        self.assertNotEqual(conversation.guest_token_hash, token)
        self.assertIn("HttpOnly", cookie)

    async def test_returning_guest_reuses_conversation_without_new_cookie(self):
        existing = SimpleNamespace(id=5)
        db, response = make_db(existing), Response()

        conversation, is_new = await get_conversation(
            db, ChatRequest(message="hi"), None, "token", response
        )

        self.assertIs(conversation, existing)
        self.assertFalse(is_new)
        self.assertNotIn("set-cookie", response.headers)

    async def test_guest_cannot_pick_a_conversation(self):
        with self.assertRaises(HTTPException) as caught:
            await get_conversation(
                make_db(), ChatRequest(message="hi", conversation_id=1), None, None, Response()
            )
        self.assertEqual(caught.exception.status_code, 403)

    async def test_user_cannot_open_someone_elses_conversation(self):
        user = SimpleNamespace(id=1)
        with self.assertRaises(HTTPException) as caught:
            await get_conversation(
                make_db(None), ChatRequest(message="hi", conversation_id=9), user, None, Response()
            )
        self.assertEqual(caught.exception.status_code, 404)


class RateLimitTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.redis_url = os.getenv("TEST_REDIS_URL", "redis://127.0.0.1:6379/0")
        self.redis = Redis.from_url(self.redis_url, decode_responses=True)
        self.addAsyncCleanup(self.redis.aclose)
        await self.redis.ping()
        self.key = f"test:{uuid4().hex}"
        self.redis_key = f"rate_limit:{self.key}"
        self.addAsyncCleanup(self.redis.delete, self.redis_key)

    async def test_blocks_after_limit(self):
        for _ in range(10):
            await check_rate_limit(self.redis, self.key)
        with self.assertRaises(HTTPException) as caught:
            await check_rate_limit(self.redis, self.key)
        self.assertEqual(caught.exception.status_code, 429)

    async def test_old_requests_expire_from_rolling_window(self):
        seconds, microseconds = await self.redis.time()
        now = seconds * 1000 + microseconds // 1000
        old_requests = {f"old-{index}": now - 61_000 for index in range(10)}
        await self.redis.zadd(self.redis_key, {**old_requests, "recent": now - 1_000})

        await check_rate_limit(self.redis, self.key)

        self.assertIsNone(await self.redis.zscore(self.redis_key, "old-0"))
        self.assertIsNotNone(await self.redis.zscore(self.redis_key, "recent"))
        self.assertEqual(await self.redis.zcard(self.redis_key), 2)
        self.assertGreater(await self.redis.pttl(self.redis_key), 0)

    async def test_concurrent_requests_share_an_atomic_limit(self):
        other_client = Redis.from_url(self.redis_url, decode_responses=True)
        self.addAsyncCleanup(other_client.aclose)
        results = await asyncio.gather(
            *(check_rate_limit(self.redis if index % 2 == 0 else other_client, self.key)
              for index in range(30)),
            return_exceptions=True,
        )

        self.assertEqual(sum(result is None for result in results), 10)
        rejected = [result for result in results if result is not None]
        self.assertEqual(len(rejected), 20)
        self.assertTrue(all(isinstance(result, HTTPException) and result.status_code == 429 for result in rejected))
        self.assertEqual(await self.redis.zcard(self.redis_key), 10)


class RateLimitFailureTests(unittest.IsolatedAsyncioTestCase):
    async def test_connection_failure_returns_503(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as unavailable:
            unavailable.bind(("127.0.0.1", 0))
            port = unavailable.getsockname()[1]
            redis = Redis(
                host="127.0.0.1",
                port=port,
                socket_connect_timeout=1,
                retry=Retry(NoBackoff(), 0),
            )
            self.addAsyncCleanup(redis.aclose)
            with self.assertLogs("app.chat.limits", level="ERROR"):
                with self.assertRaises(HTTPException) as caught:
                    await check_rate_limit(redis, "test:unavailable")

        self.assertEqual(caught.exception.status_code, 503)


class RedisLifespanTests(unittest.IsolatedAsyncioTestCase):
    async def test_client_is_shared_and_closed_on_shutdown(self):
        from app.main import lifespan

        app = SimpleNamespace(state=SimpleNamespace())
        redis = SimpleNamespace(aclose=AsyncMock())
        with patch.dict(os.environ, {"REDIS_URL": "redis://127.0.0.1:6379/0"}), \
             patch("app.main.Redis.from_url", return_value=redis) as create_client:
            async with lifespan(app):
                self.assertIs(app.state.redis, redis)
                redis.aclose.assert_not_awaited()

        create_client.assert_called_once_with(
            "redis://127.0.0.1:6379/0",
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        redis.aclose.assert_awaited_once()


class DailyTokenUsageTests(unittest.IsolatedAsyncioTestCase):
    async def test_daily_usage_includes_conversation_titles(self):
        db = Mock()
        db.scalar = AsyncMock(side_effect=[100, 25])
        self.assertEqual(await limits_module.tokens_used_today(db), 125)
        self.assertIn("title_generated_at", str(db.scalar.await_args_list[1].args[0]))


class ChatRequestTests(unittest.TestCase):
    def test_rejects_unknown_and_oversized_input(self):
        from pydantic import ValidationError

        self.assertEqual(len(ChatRequest(message="x" * 6000).message), 6000)
        for data in ({"message": "x" * 6001}, {"message": "hi", "user_id": 1}, {"message": " "}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                ChatRequest(**data)


class SendMessageTests(unittest.IsolatedAsyncioTestCase):
    async def test_redis_failure_prevents_chat_processing(self):
        from app.chat.chat import send_message

        request = make_request()
        budget = AsyncMock()
        with patch(
            "app.chat.chat.check_rate_limit",
            new=AsyncMock(side_effect=HTTPException(status_code=503, detail="Unavailable")),
        ), patch("app.chat.chat.tokens_used_today", new=budget):
            with self.assertRaises(HTTPException) as caught:
                await send_message(ChatRequest(message="Hi"), request, Response(), Mock(), None, None)

        self.assertEqual(caught.exception.status_code, 503)
        budget.assert_not_awaited()

    async def test_chat_saves_messages_without_removed_user_id_column(self):
        from app.ai.context import ChatResult
        from app.chat.chat import send_message
        from app.messages.models import Message

        db = Mock()
        db.commit = AsyncMock()
        request = make_request()
        with patch("app.chat.chat.check_rate_limit", new_callable=AsyncMock) as limiter, patch(
            "app.chat.chat.tokens_used_today", new=AsyncMock(return_value=0)
        ), patch(
            "app.chat.chat.get_conversation",
            new=AsyncMock(return_value=(SimpleNamespace(id=7), True)),
        ), patch(
            "app.chat.chat.chat", new=AsyncMock(return_value=ChatResult(reply="Hello"))
        ):
            result = await send_message(
                ChatRequest(message="Hi"), request, Response(), db, SimpleNamespace(id=1), None
            )
        limiter.assert_any_await(request.app.state.redis, "ip:127.0.0.1")
        limiter.assert_any_await(request.app.state.redis, "conversation:7")
        self.assertEqual(limiter.await_count, 2)
        self.assertEqual(result.reply, "Hello")
        self.assertTrue(result.is_new)
        messages = [call.args[0] for call in db.add.call_args_list]
        self.assertEqual([message.role for message in messages], ["user", "assistant"])
        self.assertTrue(all(isinstance(message, Message) for message in messages))
        self.assertEqual(db.commit.await_count, 2)

    async def test_daily_token_budget_returns_503_before_any_work(self):
        from app.ai.config import DAILY_TOKEN_LIMIT
        from app.chat.chat import send_message

        request = make_request()
        agent_call = AsyncMock()
        get_conv = AsyncMock()
        with patch("app.chat.chat.check_rate_limit", new_callable=AsyncMock), patch(
            "app.chat.chat.tokens_used_today", new=AsyncMock(return_value=DAILY_TOKEN_LIMIT)
        ), patch("app.chat.chat.get_conversation", new=get_conv), patch(
            "app.chat.chat.chat", new=agent_call
        ):
            with self.assertRaises(HTTPException) as caught:
                await send_message(
                    ChatRequest(message="Hi"), request, Response(), Mock(), None, None
                )

        self.assertEqual(caught.exception.status_code, 503)
        get_conv.assert_not_awaited()
        agent_call.assert_not_awaited()

    async def test_turn_log_has_metrics_but_never_message_text(self):
        from app.ai.context import ChatResult
        from app.chat.chat import send_message

        db = Mock()
        db.commit = AsyncMock()
        request = make_request()
        secret = "my email is recruiter@example.com"
        result = ChatResult("Reply text", 10, 5, ["search_portfolio"])
        with patch("app.chat.chat.check_rate_limit", new_callable=AsyncMock), patch(
            "app.chat.chat.tokens_used_today", new=AsyncMock(return_value=0)
        ), patch(
            "app.chat.chat.get_conversation",
            new=AsyncMock(return_value=(SimpleNamespace(id=7), True)),
        ), patch("app.chat.chat.chat", new=AsyncMock(return_value=result)):
            with self.assertLogs("app.chat.chat", level="INFO") as logs:
                await send_message(
                    ChatRequest(message=secret), request, Response(), db, None, None
                )

        line = next(record.getMessage() for record in logs.records if "chat_turn" in record.getMessage())
        data = json.loads(line.split("chat_turn ", 1)[1])
        self.assertEqual(data["conversation_id"], 7)
        self.assertEqual(data["tools_called"], ["search_portfolio"])
        self.assertEqual((data["prompt_tokens"], data["completion_tokens"]), (10, 5))
        self.assertIn("latency_ms", data)
        self.assertNotIn("recruiter@example.com", line)
        self.assertNotIn("Reply text", line)


if __name__ == "__main__":
    unittest.main()
