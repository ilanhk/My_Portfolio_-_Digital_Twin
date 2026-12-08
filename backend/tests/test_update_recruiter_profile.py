import unittest
from unittest.mock import AsyncMock, Mock

from pydantic import ValidationError

from app.ai.tools.update_recruiter_profile import (
    RecruiterProfileInput,
    update_recruiter_profile,
)
from app.users.models import User


class RecruiterProfileTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.db = Mock()
        self.db.scalar = AsyncMock()
        self.db.execute = AsyncMock()
        self.db.execute.return_value = Mock()
        self.db.commit = AsyncMock()

    async def test_signed_in_user_only_fills_null_fields(self):
        user = User(
            id=1,
            full_name="Original",
            email="original@example.com",
            company="Existing",
            phone_number=None,
        )
        self.db.scalar.return_value = user
        request = RecruiterProfileInput(
            full_name="Different",
            email="different@example.com",
            company="Different",
            phone_number="123",
            job_description="Role",
        )
        result = await update_recruiter_profile(
            self.db, request, authenticated_user_id=1, consent_to_save=True
        )
        self.assertEqual(user.full_name, "Original")
        self.assertEqual(user.email, "original@example.com")
        self.assertEqual(user.company, "Existing")
        self.assertEqual(user.phone_number, "123")
        self.assertEqual(result["updated_fields"], ["phone_number"])
        self.assertEqual(result["unavailable_fields"], ["job_description"])
        self.db.commit.assert_awaited_once()

    async def test_guest_requires_name_and_email(self):
        result = await update_recruiter_profile(
            self.db,
            RecruiterProfileInput(full_name="Guest"),
            authenticated_user_id=None,
            consent_to_save=True,
        )
        self.assertFalse(result["saved"])
        self.db.execute.assert_not_awaited()

    async def test_guest_email_must_be_valid(self):
        result = await update_recruiter_profile(
            self.db,
            RecruiterProfileInput(full_name="Guest", email="invalid"),
            authenticated_user_id=None,
            consent_to_save=True,
        )
        self.assertFalse(result["saved"])
        self.db.execute.assert_not_awaited()

    async def test_guest_creation_contains_only_supplied_fields(self):
        self.db.execute.return_value.scalar_one_or_none.return_value = 10
        result = await update_recruiter_profile(
            self.db,
            RecruiterProfileInput(
                full_name="Guest", email="guest@example.com", company="Example"
            ),
            authenticated_user_id=None,
            consent_to_save=True,
        )
        statement = self.db.execute.await_args.args[0]
        params = statement.compile().params
        self.assertEqual(params["full_name"], "Guest")
        self.assertEqual(params["email"], "guest@example.com")
        self.assertEqual(params["company"], "Example")
        self.assertNotIn("phone_number", params)
        self.assertTrue(result["created"])
        self.db.commit.assert_awaited_once()

    async def test_existing_guest_email_is_not_linked_or_updated(self):
        self.db.execute.return_value.scalar_one_or_none.return_value = None
        result = await update_recruiter_profile(
            self.db,
            RecruiterProfileInput(full_name="Guest", email="guest@example.com"),
            authenticated_user_id=None,
            consent_to_save=True,
        )
        self.assertFalse(result["saved"])
        self.db.commit.assert_not_awaited()

    async def test_no_consent_or_unknown_user_never_saves(self):
        request = RecruiterProfileInput(company="Example")
        result = await update_recruiter_profile(
            self.db, request, authenticated_user_id=1, consent_to_save=False
        )
        self.assertFalse(result["saved"])
        self.db.scalar.assert_not_awaited()

        self.db.scalar.return_value = None
        result = await update_recruiter_profile(
            self.db, request, authenticated_user_id=1, consent_to_save=True
        )
        self.assertFalse(result["saved"])
        self.db.commit.assert_not_awaited()

    def test_rejects_identity_and_blank_fields(self):
        for data in ({"user_id": 1}, {"company": "   "}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                RecruiterProfileInput(**data)
