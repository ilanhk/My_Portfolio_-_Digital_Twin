import unittest
from unittest.mock import AsyncMock, Mock

import jwt
from fastapi import HTTPException, Response

from app.auth.auth import SECRET_KEY, Verify2FARequest, verify_2fa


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
