import unittest
from unittest.mock import AsyncMock, Mock

from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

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
        self.db.rollback = AsyncMock()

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
            self.db, request, authenticated_user_id=1, consent_to_save=True, conversation_id=7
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
            conversation_id=7,
        )
        self.assertFalse(result["saved"])
        self.db.execute.assert_not_awaited()

    async def test_guest_email_must_be_valid(self):
        result = await update_recruiter_profile(
            self.db,
            RecruiterProfileInput(full_name="Guest", email="invalid"),
            authenticated_user_id=None,
            consent_to_save=True,
            conversation_id=7,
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
            conversation_id=7,
        )
        statement = self.db.execute.await_args_list[0].args[0]
        params = statement.compile().params
        self.assertEqual(params["full_name"], "Guest")
        self.assertEqual(params["email"], "guest@example.com")
        self.assertEqual(params["company"], "Example")
        self.assertNotIn("phone_number", params)
        self.assertTrue(result["created"])
        link = self.db.execute.await_args_list[1].args[0]
        self.assertEqual(link.compile().params["visitor_id"], 10)
        self.assertEqual(link.compile().params["id_1"], 7)
        self.db.commit.assert_awaited_once()

    async def test_existing_guest_email_is_not_linked_or_updated(self):
        self.db.execute.return_value.scalar_one_or_none.return_value = None
        result = await update_recruiter_profile(
            self.db,
            RecruiterProfileInput(full_name="Guest", email="guest@example.com"),
            authenticated_user_id=None,
            consent_to_save=True,
            conversation_id=7,
        )
        self.assertFalse(result["saved"])
        self.assertEqual(self.db.execute.await_count, 1)
        self.db.commit.assert_not_awaited()

    async def test_guest_creation_rolls_back_if_conversation_cannot_be_linked(self):
        created = Mock()
        created.scalar_one_or_none.return_value = 10
        missing = Mock()
        missing.scalar_one_or_none.return_value = None
        self.db.execute.side_effect = [created, missing]
        result = await update_recruiter_profile(
            self.db,
            RecruiterProfileInput(full_name="Guest", email="guest@example.com"),
            authenticated_user_id=None,
            consent_to_save=True,
            conversation_id=7,
        )
        self.assertFalse(result["saved"])
        self.db.rollback.assert_awaited_once()
        self.db.commit.assert_not_awaited()

    async def test_guest_creation_rolls_back_on_database_error(self):
        created = Mock()
        created.scalar_one_or_none.return_value = 10
        self.db.execute.side_effect = [created, SQLAlchemyError("database error")]
        with self.assertRaises(SQLAlchemyError):
            await update_recruiter_profile(
                self.db,
                RecruiterProfileInput(full_name="Guest", email="guest@example.com"),
                authenticated_user_id=None,
                consent_to_save=True,
                conversation_id=7,
            )
        self.db.rollback.assert_awaited_once()
        self.db.commit.assert_not_awaited()

    async def test_guest_profile_and_conversation_link_are_saved_together(self):
        engine = create_engine("sqlite://")
        try:
            with engine.begin() as connection:
                connection.execute(text("CREATE TABLE visitors (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, phone_number TEXT, company TEXT, job_title TEXT, hiring_for TEXT, job_description TEXT, notes TEXT)"))
                connection.execute(text("CREATE TABLE conversations (id INTEGER PRIMARY KEY, user_id INTEGER, visitor_id INTEGER, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)"))
                connection.execute(text("INSERT INTO conversations (id) VALUES (7)"))
            with Session(engine) as session:
                self.db.execute.side_effect = lambda statement: session.execute(statement)
                self.db.commit.side_effect = session.commit
                self.db.rollback.side_effect = session.rollback
                result = await update_recruiter_profile(
                    self.db,
                    RecruiterProfileInput(full_name="Guest", email="guest@example.com"),
                    authenticated_user_id=None,
                    consent_to_save=True,
                    conversation_id=7,
                )
                self.assertTrue(result["saved"])
                visitor_id = session.execute(text("SELECT id FROM visitors")).scalar_one()
                self.assertEqual(session.execute(text("SELECT visitor_id FROM conversations WHERE id = 7")).scalar_one(), visitor_id)
        finally:
            engine.dispose()

    async def test_no_consent_or_unknown_user_never_saves(self):
        request = RecruiterProfileInput(company="Example")
        result = await update_recruiter_profile(
            self.db, request, authenticated_user_id=1, consent_to_save=False, conversation_id=7
        )
        self.assertFalse(result["saved"])
        self.db.scalar.assert_not_awaited()

        guest_result = await update_recruiter_profile(
            self.db,
            RecruiterProfileInput(full_name="Guest", email="guest@example.com"),
            authenticated_user_id=None,
            consent_to_save=False,
            conversation_id=7,
        )
        self.assertFalse(guest_result["saved"])
        self.db.execute.assert_not_awaited()

        self.db.scalar.return_value = None
        result = await update_recruiter_profile(
            self.db, request, authenticated_user_id=1, consent_to_save=True, conversation_id=7
        )
        self.assertFalse(result["saved"])
        self.db.commit.assert_not_awaited()

    def test_rejects_identity_and_blank_fields(self):
        for data in ({"user_id": 1}, {"company": "   "}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                RecruiterProfileInput(**data)
