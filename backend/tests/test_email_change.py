import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from fastapi import HTTPException

from app.auth.auth import verify_email
from app.auth.schemas import VerifyEmailRequest


class EmailChangeVerificationTests(unittest.IsolatedAsyncioTestCase):
    async def test_registration_token_still_verifies_existing_email(self):
        token_result = Mock()
        token_result.first.return_value = SimpleNamespace(
            user_id=1, email="old@example.com", purpose="verify_email"
        )
        update_result = Mock()
        update_result.first.return_value = (1,)
        db = Mock()
        db.execute = AsyncMock(side_effect=[token_result, update_result])
        db.commit = AsyncMock()

        await verify_email(VerifyEmailRequest(token="token"), db)

        self.assertIn("email_verified = true", str(db.execute.await_args_list[1].args[0]))
        db.commit.assert_awaited_once()

    async def test_change_token_updates_email_after_verification(self):
        token_result = Mock()
        token_result.first.return_value = SimpleNamespace(
            user_id=1, email="new@example.com", purpose="change_email"
        )
        update_result = Mock()
        update_result.first.return_value = (1,)
        db = Mock()
        db.execute = AsyncMock(side_effect=[token_result, update_result])
        db.commit = AsyncMock()
        db.rollback = AsyncMock()

        result = await verify_email(VerifyEmailRequest(token="token"), db)

        self.assertEqual(result["message"], "Email verified")
        query, params = db.execute.await_args_list[1].args
        self.assertIn("SET email = :email", str(query))
        self.assertEqual(params, {"user_id": 1, "email": "new@example.com"})
        db.commit.assert_awaited_once()

    async def test_expired_or_used_token_is_rejected(self):
        result = Mock()
        result.first.return_value = None
        db = Mock()
        db.execute = AsyncMock(return_value=result)
        db.rollback = AsyncMock()
        db.commit = AsyncMock()

        with self.assertRaises(HTTPException) as error:
            await verify_email(VerifyEmailRequest(token="expired"), db)

        self.assertEqual(error.exception.status_code, 400)
        db.rollback.assert_awaited_once()
        db.commit.assert_not_awaited()
