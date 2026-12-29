import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from app.auth.dependencies import get_current_user
from app.conversations.conversations import router
from app.database import get_db


class ConversationHistoryTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        self.connection = self.engine.connect()
        for sql in (
            "CREATE TABLE conversations (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, title_generated BOOLEAN, created_at TEXT, updated_at TEXT, title_generated_at TEXT, title_prompt_tokens INTEGER, title_completion_tokens INTEGER)",
            "CREATE TABLE messages (id INTEGER PRIMARY KEY, conversation_id INTEGER, role TEXT, content TEXT, prompt_tokens INTEGER, completion_tokens INTEGER)",
            "INSERT INTO conversations VALUES (1, 1, 'First message', 0, '2026-01-01', '2026-01-02', NULL, NULL, NULL), (2, 2, 'Private chat', 0, '2026-01-01', '2026-01-01', NULL, NULL, NULL)",
            "INSERT INTO messages VALUES (1, 1, 'user', 'First message', NULL, NULL), (2, 1, 'assistant', 'Reply', 5, 3), (3, 2, 'user', 'Private', NULL, NULL)",
        ):
            self.connection.exec_driver_sql(sql)
        self.connection.commit()
        connection = self.connection

        class Database:
            async def execute(self, query, params=None):
                return connection.execute(text(str(query).replace(" FOR UPDATE", "")), params or {})

            async def commit(self):
                connection.commit()

        self.app = FastAPI()
        self.app.include_router(router)
        self.app.state.redis = SimpleNamespace(eval=AsyncMock(return_value=1))
        self.app.dependency_overrides[get_db] = lambda: Database()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.connection.close()
        self.engine.dispose()

    def sign_in(self):
        self.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1, role="user")

    def test_history_requires_login_and_only_returns_owned_conversations(self):
        self.assertEqual(self.client.get("/conversations/mine").status_code, 401)
        self.assertEqual(self.client.get("/conversations/mine/1/messages").status_code, 401)
        self.sign_in()
        self.assertEqual([item["id"] for item in self.client.get("/conversations/mine").json()], [1])
        self.assertEqual([item["content"] for item in self.client.get("/conversations/mine/1/messages").json()], ["First message", "Reply"])
        self.assertEqual(self.client.get("/conversations/mine/2/messages").status_code, 404)
        self.assertEqual(self.client.get("/conversations/mine/999/messages").status_code, 404)
        self.assertEqual(self.client.post("/conversations/mine/2/title").status_code, 404)
        self.assertEqual(self.client.get("/conversations/").status_code, 403)

    def test_title_is_saved_once_and_usage_is_counted(self):
        self.sign_in()
        generate = AsyncMock(return_value=("A short title", 12, 4))
        with patch("app.conversations.conversations.check_rate_limit", new_callable=AsyncMock) as limiter, \
             patch("app.conversations.conversations.tokens_used_today", new=AsyncMock(return_value=0)), \
             patch("app.conversations.conversations.generate_conversation_title", new=generate):
            self.assertEqual(self.client.post("/conversations/mine/1/title").json(), {"title": "A short title"})
            self.assertEqual(self.client.post("/conversations/mine/1/title").json(), {"title": "A short title"})
        limiter.assert_any_await(self.app.state.redis, "title:user:1")
        generate.assert_awaited_once_with("First message")
        row = self.connection.execute(text("SELECT title, title_generated FROM conversations WHERE id = 1")).first()
        self.assertEqual(tuple(row), ("A short title", 1))
        usage = self.connection.execute(text("SELECT title_prompt_tokens, title_completion_tokens, title_generated_at FROM conversations WHERE id = 1")).first()
        self.assertEqual(tuple(usage[:2]), (12, 4))
        self.assertIsNotNone(usage.title_generated_at)

    def test_title_returns_503_when_redis_is_unavailable(self):
        self.sign_in()
        self.app.state.redis.eval.side_effect = RedisConnectionError("Redis unavailable")
        with self.assertLogs("app.chat.limits", level="ERROR"):
            response = self.client.post("/conversations/mine/1/title")
        self.assertEqual(response.status_code, 503)
        row = self.connection.execute(text("SELECT title_generated FROM conversations WHERE id = 1")).first()
        self.assertFalse(row[0])

    def test_failed_title_keeps_first_message_and_can_be_retried(self):
        self.sign_in()
        generate = AsyncMock(side_effect=[ValueError("empty title"), ("Retry title", 1, 1)])
        with patch("app.conversations.conversations.check_rate_limit", new_callable=AsyncMock), \
             patch("app.conversations.conversations.tokens_used_today", new=AsyncMock(return_value=0)), \
             patch("app.conversations.conversations.generate_conversation_title", new=generate):
            self.assertEqual(self.client.post("/conversations/mine/1/title").status_code, 502)
            self.assertEqual(self.client.get("/conversations/mine").json()[0]["title"], "First message")
            self.assertEqual(self.client.post("/conversations/mine/1/title").json()["title"], "Retry title")
