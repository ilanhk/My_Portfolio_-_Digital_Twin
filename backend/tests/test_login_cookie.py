import unittest
import hashlib
import hmac
from unittest.mock import AsyncMock, Mock, patch

import jwt
from fastapi import FastAPI, HTTPException, Response
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from app.auth import auth
from app.auth.auth import SECRET_KEY, Verify2FARequest, verify_2fa
from app.database import get_db


class LoginCookieTests(unittest.IsolatedAsyncioTestCase):
    async def test_cookie_is_issued_after_successful_verification(self):
        challenge_result = Mock()
        challenge_result.first.return_value = Mock(
            user_id=42, email="user@example.invalid", verified=True
        )
        user_result = Mock()
        user_result.first.return_value = (42,)
        db = Mock()
        db.execute = AsyncMock(side_effect=[challenge_result, user_result])
        db.commit = AsyncMock()
        response = Response()

        result = await verify_2fa(
            Verify2FARequest(challenge="test-challenge", code="123456"),
            response,
            db,
        )

        self.assertEqual(result["message"], "Login successful")
        cookie = response.headers["set-cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("Secure", cookie)
        self.assertIn("SameSite=strict", cookie)
        token = cookie.split("access_token=", 1)[1].split(";", 1)[0]
        self.assertEqual(jwt.decode(token, SECRET_KEY, algorithms=["HS256"])["sub"], "42")
        db.commit.assert_awaited_once()

    async def test_failed_code_does_not_issue_cookie(self):
        challenge_result = Mock()
        challenge_result.first.return_value = Mock(verified=False)
        db = Mock()
        db.execute = AsyncMock(return_value=challenge_result)
        db.commit = AsyncMock()
        response = Response()

        with self.assertRaises(HTTPException) as caught:
            await verify_2fa(
                Verify2FARequest(challenge="test-challenge", code="123456"),
                response,
                db,
            )

        self.assertEqual(caught.exception.status_code, 400)
        self.assertNotIn("set-cookie", response.headers)
        db.commit.assert_awaited_once()


class ResendCodeTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        self.connection = self.engine.connect()
        for query in (
            "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, email_verified BOOLEAN)",
            "CREATE TABLE login_challenges (challenge_hash TEXT PRIMARY KEY, user_id INTEGER, email TEXT, code_hash TEXT, expires_at TEXT, attempts INTEGER, consumed_at TEXT)",
            "CREATE TABLE login_attempt_limits (email_hash TEXT PRIMARY KEY, attempts INTEGER, expires_at TEXT)",
            "INSERT INTO users VALUES (1, 'user@example.invalid', 1)",
        ):
            self.connection.exec_driver_sql(query)
        self.challenge = "test-challenge"
        self.old_code = "111111"
        old_hash = hmac.new(SECRET_KEY.encode(), f"2fa:{self.challenge}:{self.old_code}".encode(), hashlib.sha256).hexdigest()
        self.connection.execute(text(
            "INSERT INTO login_challenges VALUES (:challenge_hash, 1, 'user@example.invalid', :code_hash, datetime(CURRENT_TIMESTAMP, '+10 minutes'), 0, NULL)"
        ), {"challenge_hash": hashlib.sha256(self.challenge.encode()).hexdigest(), "code_hash": old_hash})
        self.connection.commit()
        connection = self.connection

        class Database:
            async def execute(self, query, params=None):
                sql = str(query).replace("CURRENT_TIMESTAMP + INTERVAL '1 minute'", "datetime(CURRENT_TIMESTAMP, '+1 minute')")
                return connection.execute(text(sql), params or {})

            async def commit(self):
                connection.commit()

            async def rollback(self):
                connection.rollback()

        app = FastAPI()
        app.include_router(auth.router)
        app.dependency_overrides[get_db] = lambda: Database()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.connection.close()
        self.engine.dispose()

    def test_resend_rotates_code_limits_retries_and_preserves_attempts(self):
        self.connection.execute(text("UPDATE login_challenges SET attempts = 2"))
        self.connection.commit()
        original_expiry = self.connection.execute(text("SELECT expires_at FROM login_challenges")).scalar_one()
        with patch("app.auth.auth.generate_2fa_code", return_value="222222"), \
             patch("app.auth.auth.send_2fa_email", new_callable=AsyncMock) as send:
            response = self.client.post("/auth/resend-2fa", json={"challenge": self.challenge})
            self.assertEqual(response.status_code, 200)
            send.assert_awaited_once_with("user@example.invalid", "222222")
            self.assertEqual(self.client.post("/auth/resend-2fa", json={"challenge": self.challenge}).status_code, 429)
        row = self.connection.execute(text("SELECT attempts, expires_at FROM login_challenges")).first()
        self.assertEqual(row.attempts, 2)
        self.assertEqual(row.expires_at, original_expiry)
        self.assertEqual(self.client.post("/auth/verify-2fa", json={"challenge": self.challenge, "code": self.old_code}).status_code, 400)
        self.assertEqual(self.client.post("/auth/verify-2fa", json={"challenge": self.challenge, "code": "222222"}).status_code, 200)

    def test_expired_consumed_or_exhausted_challenges_cannot_resend(self):
        with patch("app.auth.auth.send_2fa_email", new_callable=AsyncMock) as send:
            for field in ("expires_at = '2000-01-01'", "consumed_at = CURRENT_TIMESTAMP", "attempts = 5"):
                with self.subTest(field=field):
                    self.connection.execute(text("UPDATE login_challenges SET expires_at = datetime(CURRENT_TIMESTAMP, '+10 minutes'), consumed_at = NULL, attempts = 0"))
                    self.connection.execute(text(f"UPDATE login_challenges SET {field}"))
                    self.connection.commit()
                    self.assertEqual(self.client.post("/auth/resend-2fa", json={"challenge": self.challenge}).status_code, 400)
            send.assert_not_awaited()

    def test_email_failure_keeps_previous_code_and_applies_cooldown(self):
        with patch("app.auth.auth.send_2fa_email", new_callable=AsyncMock, side_effect=RuntimeError("delivery error")):
            self.assertEqual(self.client.post("/auth/resend-2fa", json={"challenge": self.challenge}).status_code, 502)
            self.assertEqual(self.client.post("/auth/resend-2fa", json={"challenge": self.challenge}).status_code, 429)
        self.assertEqual(self.client.post("/auth/verify-2fa", json={"challenge": self.challenge, "code": self.old_code}).status_code, 200)

