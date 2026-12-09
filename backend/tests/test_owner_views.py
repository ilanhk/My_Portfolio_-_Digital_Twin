import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth.dependencies import get_current_user
from app.conversations import conversations
from app.database import get_db
from app.unknown_questions import unknown_questions
from app.users.models import User
from app.visitors import visitors


def mapping_row(values):
    return SimpleNamespace(_mapping=values)


class OwnerViewTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(conversations.router)
        self.app.include_router(unknown_questions.router)
        self.app.include_router(visitors.router)
        self.db = Mock()
        self.db.execute = AsyncMock()
        self.db.get = AsyncMock()
        self.db.commit = AsyncMock()
        self.db.refresh = AsyncMock()
        self.db.delete = AsyncMock()
        self.app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()

    def authenticate_as(self, role="owner"):
        self.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
            id=3, role=role
        )

    def result(self, rows=(), first=None):
        result = Mock()
        result.fetchall.return_value = rows
        result.first.return_value = first
        result.scalars.return_value.all.return_value = rows
        self.db.execute.return_value = result

    def test_owner_endpoints_reject_anonymous_and_regular_users(self):
        paths = (
            "/conversations/",
            "/conversations/1",
            "/unknown-questions/",
            "/visitors/",
            "/visitors/1",
        )
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)

        self.authenticate_as("user")
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 403)
        self.db.execute.assert_not_awaited()
        self.db.get.assert_not_awaited()

    def test_conversation_list_is_bounded_and_never_exposes_guest_token_hash(self):
        self.authenticate_as()
        self.result(rows=[mapping_row({
            "id": 8,
            "user_id": None,
            "title": "Guest chat",
            "summary": None,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        })])

        response = self.client.get("/conversations/?limit=20&offset=10")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["id"], 8)
        self.assertNotIn("guest_token_hash", response.json()[0])
        query, params = self.db.execute.await_args.args
        self.assertIn("LIMIT :limit OFFSET :offset", str(query))
        self.assertEqual(params, {"limit": 20, "offset": 10})
        self.assertEqual(self.client.get("/conversations/?limit=101").status_code, 422)

    def test_unknown_question_list_returns_questions_with_pagination(self):
        self.authenticate_as()
        self.result(rows=[mapping_row({
            "id": 2,
            "conversation_id": 8,
            "question": "What is the notice period?",
            "created_at": datetime.now(timezone.utc),
        })])

        response = self.client.get("/unknown-questions/?limit=5")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["question"], "What is the notice period?")
        self.assertEqual(self.db.execute.await_args.args[1], {"limit": 5, "offset": 0})

    def test_visitors_are_listed_and_read_by_owner_only(self):
        self.authenticate_as()
        created_at = datetime.now(timezone.utc)
        visitor = SimpleNamespace(
            id=6,
            full_name="Recruiter",
            email="recruiter@example.invalid",
            phone_number=None,
            company="Example",
            job_title="Talent Partner",
            hiring_for="Engineer",
            job_description="Role",
            notes=None,
            created_at=created_at,
            updated_at=created_at,
        )
        self.result(rows=[visitor])

        response = self.client.get("/visitors/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["email"], visitor.email)
        self.assertEqual(response.json()[0]["company"], "Example")
        self.db.execute.assert_awaited_once()

        self.db.get.return_value = visitor
        response = self.client.get("/visitors/6")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], 6)
        self.db.get.assert_awaited_once()

    def test_routes_are_registered_in_application(self):
        from app.main import app

        paths = app.openapi()["paths"]
        self.assertIn("/conversations/", paths)
        self.assertIn("/conversations/{conversation_id}", paths)
        self.assertIn("/unknown-questions/", paths)
        self.assertIn("/visitors/", paths)
        self.assertIn("/visitors/{visitor_id}", paths)


if __name__ == "__main__":
    unittest.main()
