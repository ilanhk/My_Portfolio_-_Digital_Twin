import unittest
from unittest.mock import AsyncMock, Mock, patch

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.auth.auth import RegisterRequest, password_hasher, register
from app.emails.sendemail import send_email_verification_email


class RegistrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_verification_email_uses_verified_sender(self):
        with patch("app.emails.sendemail.resend.Emails.send_async", new_callable=AsyncMock) as send:
            send.return_value = {"id": "email-id"}
            await send_email_verification_email("recipient@example.invalid", "test-token")

        params = send.await_args.args[0]
        self.assertEqual(params["from"], "Ilan Lieberman Digital Twin <noreply@mail.ilanliebermanportfolio.com>")
        self.assertEqual(params["to"], ["recipient@example.invalid"])

    async def test_registration_hashes_password_and_saves_optional_fields(self):
        db = Mock()
        db.flush = AsyncMock(side_effect=lambda: setattr(db.add.call_args.args[0], "id", 1))
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.refresh = AsyncMock()
        request = RegisterRequest(
            email="recruiter@example.invalid",
            full_name="Recruiter",
            password="Example-password1",
            company="Example",
        )

        with patch("app.auth.auth.send_email_verification_email", new_callable=AsyncMock) as send:
            response = await register(request, db)
            send.assert_awaited_once()

        user = db.add.call_args.args[0]
        self.assertTrue(password_hasher.verify(request.password, user.password_hash))
        self.assertEqual(response.company, "Example")
        self.assertNotIn("password_hash", response.model_dump())
        db.commit.assert_awaited_once()
        db.refresh.assert_awaited_once_with(user)

    async def test_failed_verification_email_does_not_save_the_account(self):
        db = Mock()
        db.flush = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.rollback = AsyncMock()
        request = RegisterRequest(
            email="recruiter@example.invalid",
            full_name="Recruiter",
            password="Example-password1",
        )

        with patch("app.auth.auth.send_email_verification_email", new_callable=AsyncMock,
                   side_effect=RuntimeError("delivery error")):
            with self.assertRaises(HTTPException) as caught:
                await register(request, db)

        self.assertEqual(caught.exception.status_code, 502)
        db.rollback.assert_awaited_once()
        db.commit.assert_not_awaited()

    async def test_duplicate_email_rolls_back(self):
        class DuplicateError(Exception):
            sqlstate = "23505"
            diag = Mock(constraint_name="users_email_key")

        db = Mock()
        db.flush = AsyncMock(side_effect=IntegrityError(None, None, DuplicateError()))
        db.commit = AsyncMock(side_effect=IntegrityError(None, None, DuplicateError()))
        db.rollback = AsyncMock()
        request = RegisterRequest(
            email="recruiter@example.invalid",
            full_name="Recruiter",
            password="Example-password1",
        )

        with self.assertRaises(HTTPException) as caught:
            await register(request, db)

        self.assertEqual(caught.exception.status_code, 409)
        db.rollback.assert_awaited_once()

    async def test_other_integrity_errors_are_not_reported_as_duplicate_email(self):
        db = Mock()
        db.flush = AsyncMock(side_effect=IntegrityError(None, None, Exception()))
        db.commit = AsyncMock(side_effect=IntegrityError(None, None, Exception()))
        db.rollback = AsyncMock()
        request = RegisterRequest(
            email="recruiter@example.invalid",
            full_name="Recruiter",
            password="Example-password1",
        )

        with self.assertRaises(IntegrityError):
            await register(request, db)

        db.rollback.assert_awaited_once()
