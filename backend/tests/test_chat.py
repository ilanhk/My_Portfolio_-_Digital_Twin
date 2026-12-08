import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi import HTTPException, Response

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


class RateLimitTests(unittest.TestCase):
    def test_blocks_after_limit(self):
        limits_module._recent_requests.clear()
        for _ in range(limits_module.RATE_LIMIT_PER_MINUTE):
            check_rate_limit("ip:test")
        with self.assertRaises(HTTPException) as caught:
            check_rate_limit("ip:test")
        self.assertEqual(caught.exception.status_code, 429)


class ChatRequestTests(unittest.TestCase):
    def test_rejects_unknown_and_oversized_input(self):
        from pydantic import ValidationError

        for data in ({"message": "x" * 2001}, {"message": "hi", "user_id": 1}, {"message": " "}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                ChatRequest(**data)


class SendMessageTests(unittest.IsolatedAsyncioTestCase):
    async def test_chat_saves_messages_without_removed_user_id_column(self):
        from app.ai.context import ChatResult
        from app.chat.chat import send_message
        from app.messages.models import Message

        db = Mock()
        db.commit = AsyncMock()
        request = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"))
        with patch("app.chat.chat.check_rate_limit"), patch(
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
        self.assertEqual(result.reply, "Hello")
        messages = [call.args[0] for call in db.add.call_args_list]
        self.assertEqual([message.role for message in messages], ["user", "assistant"])
        self.assertTrue(all(isinstance(message, Message) for message in messages))
        self.assertEqual(db.commit.await_count, 2)


if __name__ == "__main__":
    unittest.main()
