import unittest
from unittest.mock import AsyncMock, Mock

from fastapi import HTTPException
from pydantic import ValidationError

from app.visitors.models import Visitor
from app.visitors.schemas import VisitorUpdate
from app.visitors.visitors import update_visitor


class VisitorUpdateTests(unittest.IsolatedAsyncioTestCase):
    async def test_updates_supplied_fields_without_changing_other_fields(self):
        visitor = Visitor(
            full_name="Original",
            email="original@example.invalid",
            company="Old company",
            phone_number="123",
        )
        db = Mock()
        db.get = AsyncMock(return_value=visitor)
        db.commit = AsyncMock()
        request = VisitorUpdate(
            full_name="New name",
            phone_number=None,
            company="New company",
            job_title="Recruiter",
            hiring_for="Engineer",
            job_description="Build software",
            notes="Follow up",
        )

        await update_visitor(1, request, db)

        self.assertEqual(visitor.full_name, "New name")
        self.assertEqual(visitor.email, "original@example.invalid")
        self.assertIsNone(visitor.phone_number)
        self.assertEqual(visitor.company, "New company")
        self.assertEqual(visitor.job_title, "Recruiter")
        self.assertEqual(visitor.hiring_for, "Engineer")
        self.assertEqual(visitor.job_description, "Build software")
        self.assertEqual(visitor.notes, "Follow up")
        db.commit.assert_awaited_once()

    async def test_missing_visitor_returns_404(self):
        db = Mock()
        db.get = AsyncMock(return_value=None)
        db.commit = AsyncMock()

        with self.assertRaises(HTTPException) as caught:
            await update_visitor(99, VisitorUpdate(company="Example"), db)

        self.assertEqual(caught.exception.status_code, 404)
        db.commit.assert_not_awaited()

    def test_rejects_null_required_columns_and_uneditable_fields(self):
        for data in ({"full_name": None}, {"email": None}, {"id": 2}):
            with self.subTest(data=data), self.assertRaises(ValidationError):
                VisitorUpdate(**data)
