import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.visitors.models import Visitor
from app.visitors.schemas import VisitorUpdate
from app.visitors.visitors import router, update_visitor


class VisitorAnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        result = Mock()
        result.fetchall.return_value = [SimpleNamespace(period=datetime(2026, 12, 28), total=2)]
        self.db = Mock()
        self.db.execute = AsyncMock(return_value=result)
        self.db.get = AsyncMock(return_value=None)
        self.app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()

    def test_analytics_requires_owner_and_routes_before_visitor_id(self):
        self.assertEqual(self.client.get("/visitors/analytics").status_code, 401)
        self.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(role="user")
        self.assertEqual(self.client.get("/visitors/analytics").status_code, 403)
        self.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(role="owner")

        for range_value in ("day", "week", "month"):
            with self.subTest(range=range_value):
                response = self.client.get("/visitors/analytics", params={"range": range_value})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), [{"date": "2026-12-28", "count": 2}])

        self.assertEqual(self.client.get("/visitors/analytics?range=year").status_code, 422)
        self.assertEqual(self.client.get("/visitors/123").status_code, 404)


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
