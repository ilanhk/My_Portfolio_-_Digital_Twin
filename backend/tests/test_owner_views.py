import unittest
import io
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from PIL import Image

from app.auth.dependencies import get_current_user
from app.conversations import conversations
from app.database import get_db
from app.projects import projects
from app.unknown_questions import unknown_questions
from app.users.models import User
from app.users import users
from app.visitors import visitors


def mapping_row(values):
    return SimpleNamespace(_mapping=values)


class OwnerViewTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(conversations.router)
        self.app.include_router(unknown_questions.router)
        self.app.include_router(visitors.router)
        self.app.include_router(projects.router)
        self.app.include_router(users.router)
        self.app.state.redis = SimpleNamespace(set=AsyncMock(return_value=True), get=AsyncMock(return_value=None))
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

    def test_user_analytics_routes_before_user_id_and_requires_owner(self):
        path = "/users/analytics"
        self.assertEqual(self.client.get(path).status_code, 401)
        self.authenticate_as("user")
        self.assertEqual(self.client.get(path).status_code, 403)
        self.authenticate_as()
        self.result(rows=[SimpleNamespace(period=datetime(2026, 12, 28), total=2)])

        response = self.client.get(path, params={"range": "week"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [{"date": "2026-12-28", "count": 2}])
        self.assertEqual(self.client.get(path, params={"range": "year"}).status_code, 422)
        self.assertEqual(self.client.get("/users/123").status_code, 404)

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

    def test_conversation_filters_apply_before_pagination(self):
        self.authenticate_as()
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        try:
            with engine.begin() as connection:
                for sql in (
                    "CREATE TABLE users (id INTEGER PRIMARY KEY, full_name TEXT, company TEXT)",
                    "CREATE TABLE visitors (id INTEGER PRIMARY KEY, full_name TEXT, company TEXT)",
                    "CREATE TABLE conversations (id INTEGER PRIMARY KEY, user_id INTEGER, visitor_id INTEGER, title TEXT, summary TEXT, created_at TEXT, updated_at TEXT, guest_token_hash TEXT)",
                    "INSERT INTO users VALUES (1, 'User One', 'Company A')",
                    "INSERT INTO visitors VALUES (2, 'Visitor Two', 'Company B')",
                    "INSERT INTO conversations VALUES (1, 1, NULL, 'User chat', NULL, '2026-01-01', '2026-01-04', NULL), (2, NULL, 2, 'Visitor chat', NULL, '2026-01-01', '2026-01-03', 'secret'), (3, NULL, NULL, 'Guest chat', NULL, '2026-01-01', '2026-01-02', 'secret'), (4, 1, NULL, 'Older user chat', NULL, '2026-01-01', '2026-01-01', NULL)",
                ):
                    connection.execute(text(sql))
            with Session(engine) as session:
                self.db.execute.side_effect = lambda query, params=None: session.execute(query, params or {})
                cases = (
                    ({"category": "registered", "limit": 1, "offset": 1}, [4]),
                    ({"category": "visitor", "visitor_id": 2}, [2]),
                    ({"category": "other"}, [3]),
                    ({"user_id": 1, "conversation_id": 1}, [1]),
                    ({"user_id": 1, "visitor_id": 2}, []),
                )
                for params, expected in cases:
                    with self.subTest(params=params):
                        response = self.client.get("/conversations/", params=params)
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual([row["id"] for row in response.json()], expected)
                        self.assertTrue(all("guest_token_hash" not in row for row in response.json()))
                visitor = self.client.get("/conversations/", params={"visitor_id": 2}).json()[0]
                self.assertEqual((visitor["full_name"], visitor["company"]), ("Visitor Two", "Company B"))
                for params in ({"conversation_id": 0}, {"visitor_id": -1}, {"category": "invalid"}):
                    self.assertEqual(self.client.get("/conversations/", params=params).status_code, 422)
        finally:
            engine.dispose()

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

    def test_pagination_limits_are_validated_for_all_lists(self):
        self.authenticate_as()
        for path in ("/unknown-questions/", "/projects/", "/users/", "/visitors/", "/conversations/"):
            for query in ("limit=0", "limit=101", "offset=-1"):
                with self.subTest(path=path, query=query):
                    self.assertEqual(self.client.get(f"{path}?{query}").status_code, 422)
        self.db.execute.assert_not_awaited()

    def test_admin_search_filters_before_pagination_and_matches_literal_text(self):
        self.authenticate_as()
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        try:
            with engine.begin() as connection:
                connection.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, full_name TEXT, email TEXT, company TEXT, job_title TEXT, hiring_for TEXT, notes TEXT, role TEXT)"))
                connection.execute(text("CREATE TABLE unknown_questions (id INTEGER PRIMARY KEY, conversation_id INTEGER, question TEXT, created_at TEXT)"))
                connection.execute(text("CREATE TABLE visitors (id INTEGER PRIMARY KEY, full_name TEXT, email TEXT, phone_number TEXT, company TEXT, job_title TEXT, hiring_for TEXT, job_description TEXT, notes TEXT, created_at DATETIME, updated_at DATETIME)"))
                for table, field in (("users", "full_name"), ("visitors", "full_name"), ("unknown_questions", "question")):
                    connection.execute(text(f"INSERT INTO {table} (id, {field}) VALUES (1, 'Alpha 100%'), (2, 'ALPHA 100x'), (3, 'alpha 100%')"))

            with Session(engine) as session:
                self.db.execute.side_effect = lambda query, params=None: session.execute(query, params or {})
                for path in ("/users/", "/visitors/", "/unknown-questions/"):
                    with self.subTest(path=path):
                        response = self.client.get(path, params={"search": "alpha 100%", "limit": 1})
                        self.assertEqual(response.status_code, 200)
                        self.assertIn(response.json()[0]["id"], (1, 3))
                        response = self.client.get(path, params={"search": "alpha 100%", "limit": 1, "offset": 1})
                        self.assertEqual(response.status_code, 200)
                        self.assertIn(response.json()[0]["id"], (1, 3))
                        self.assertEqual(self.client.get(path, params={"search": "alpha 100%", "id": 2}).json(), [])
                        self.assertEqual(self.client.get(path, params={"search": "ALPHA", "id": 2}).json()[0]["id"], 2)
                        self.assertEqual(self.client.get(path, params={"id": 0}).status_code, 422)
                        self.assertEqual(self.client.get(path, params={"search": "a" * 201}).status_code, 422)
        finally:
            engine.dispose()

    def test_only_owner_can_delete_unknown_question(self):
        self.assertEqual(self.client.delete("/unknown-questions/2").status_code, 401)
        self.authenticate_as("user")
        self.assertEqual(self.client.delete("/unknown-questions/2").status_code, 403)
        self.db.execute.assert_not_awaited()

        self.authenticate_as()
        self.result(first=(2,))
        response = self.client.delete("/unknown-questions/2")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        query, params = self.db.execute.await_args.args
        self.assertIn("DELETE FROM unknown_questions", str(query))
        self.assertEqual(params, {"question_id": 2})
        self.db.commit.assert_awaited_once()

    def test_delete_missing_unknown_question_returns_404(self):
        self.authenticate_as()
        self.result(first=None)
        response = self.client.delete("/unknown-questions/99")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Unknown question not found")
        self.db.commit.assert_not_awaited()

    def test_delete_removes_only_the_requested_question(self):
        self.authenticate_as()
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
        try:
            with engine.connect() as connection:
                connection.execute(text("CREATE TABLE unknown_questions (id INTEGER PRIMARY KEY, question TEXT)"))
                connection.execute(text("INSERT INTO unknown_questions (id, question) VALUES (1, 'First'), (2, 'Second')"))
                connection.commit()
                self.db.execute.side_effect = lambda query, params: connection.execute(query, params)
                self.db.commit.side_effect = connection.commit

                self.assertEqual(self.client.delete("/unknown-questions/1").status_code, 204)
                rows = connection.execute(text("SELECT id FROM unknown_questions ORDER BY id")).scalars().all()
                self.assertEqual(rows, [2])
                self.assertEqual(self.client.delete("/unknown-questions/1").status_code, 404)
        finally:
            engine.dispose()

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
        self.assertIn("delete", paths["/unknown-questions/{question_id}"])
        self.assertIn("/visitors/", paths)
        self.assertIn("/visitors/{visitor_id}", paths)

    def test_project_image_upload_checks_owner_and_validates_file(self):
        image = {"file": ("sample.png", b"not an image", "image/png")}
        self.assertEqual(self.client.post("/projects/5/images/upload", files=image).status_code, 401)
        self.authenticate_as("user")
        self.assertEqual(self.client.post("/projects/5/images/upload", files=image).status_code, 403)
        self.authenticate_as()
        self.result(first=(5,))
        config = {"R2_ENDPOINT_URL": "https://example.invalid", "R2_BUCKET": "bucket",
                  "R2_ACCESS_KEY_ID": "key", "R2_SECRET_ACCESS_KEY": "secret",
                  "R2_PUBLIC_BASE_URL": "https://images.example.invalid"}
        with patch.dict("os.environ", config):
            self.assertEqual(self.client.post("/projects/5/images/upload", files=image).status_code, 400)
            self.assertEqual(self.client.post("/projects/5/images/upload", files={
                "file": ("large.png", b"x" * (10 * 1024 * 1024 + 1), "image/png")
            }).status_code, 413)
        self.db.commit.assert_not_awaited()

    def test_project_image_upload_stores_public_url(self):
        self.authenticate_as()
        self.result(first=(5,))
        image = io.BytesIO()
        Image.new("RGB", (2, 2)).save(image, format="PNG")
        config = {"R2_ENDPOINT_URL": "https://example.invalid", "R2_BUCKET": "bucket",
                  "R2_ACCESS_KEY_ID": "key", "R2_SECRET_ACCESS_KEY": "secret",
                  "R2_PUBLIC_BASE_URL": "https://images.example.invalid"}
        storage = Mock()
        with patch.dict("os.environ", config), patch("app.projects.projects.boto3.client", return_value=storage):
            response = self.client.post("/projects/5/images/upload", files={
                "file": ("image.png", image.getvalue(), "image/png")
            })
        self.assertEqual(response.status_code, 200)
        uploaded = storage.put_object.call_args.kwargs
        self.assertEqual(uploaded["ContentType"], "image/png")
        self.assertTrue(uploaded["Key"].startswith("projects/5/"))
        params = self.db.execute.await_args.args[1]
        self.assertEqual(params["image_url"], f"https://images.example.invalid/{uploaded['Key']}")
        self.db.commit.assert_awaited_once()
        self.app.state.redis.set.assert_awaited_once()


class UserDeletionTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.connection = self.engine.connect()
        self.connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        for statement in (
            "CREATE TABLE users (id INTEGER PRIMARY KEY)",
            "CREATE TABLE verification_tokens (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id))",
            "CREATE TABLE login_challenges (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id))",
            "CREATE TABLE conversations (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id))",
            "CREATE TABLE messages (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), conversation_id INTEGER NOT NULL REFERENCES conversations(id))",
            "CREATE TABLE unknown_questions (id INTEGER PRIMARY KEY, conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE)",
            "CREATE TABLE recruiter_contacts (id INTEGER PRIMARY KEY, owner_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE)",
            "INSERT INTO users VALUES (1), (2)",
            "INSERT INTO verification_tokens VALUES (1, 1), (2, 2)",
            "INSERT INTO login_challenges VALUES (1, 1), (2, 2)",
            "INSERT INTO conversations VALUES (11, 1), (22, 2)",
            "INSERT INTO messages VALUES (101, 1, 11), (102, NULL, 11), (201, 2, 22), (202, 1, 22)",
            "INSERT INTO unknown_questions VALUES (1, 11), (2, 22)",
            "INSERT INTO recruiter_contacts VALUES (1, 1, 11), (2, 2, 22)",
        ):
            self.connection.exec_driver_sql(statement)
        self.connection.commit()
        self.db = Mock()
        self.db.execute = AsyncMock(side_effect=lambda query, params=None: self.connection.execute(query, params or {}))
        self.db.commit = AsyncMock(side_effect=self.connection.commit)
        self.db.rollback = AsyncMock(side_effect=self.connection.rollback)
        app = FastAPI()
        app.include_router(users.router)
        app.dependency_overrides[get_db] = lambda: self.db
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=2, role="owner")
        self.app = app
        self.client = TestClient(app, raise_server_exceptions=False)

    def tearDown(self):
        self.client.close()
        self.connection.close()
        self.engine.dispose()

    def ids(self, table):
        return self.connection.execute(text(f"SELECT id FROM {table} ORDER BY id")).scalars().all()

    def test_deletes_user_and_related_data_without_touching_other_users(self):
        self.assertEqual(self.client.delete("/users/1").status_code, 200)
        self.assertEqual(self.ids("users"), [2])
        self.assertEqual(self.ids("verification_tokens"), [2])
        self.assertEqual(self.ids("login_challenges"), [2])
        self.assertEqual(self.ids("conversations"), [22])
        self.assertEqual(self.ids("messages"), [201])
        self.assertEqual(self.ids("unknown_questions"), [2])
        self.assertEqual(self.ids("recruiter_contacts"), [2])
        self.assertEqual(self.client.delete("/users/1").status_code, 404)

    def test_failure_rolls_back_all_related_deletions(self):
        self.connection.exec_driver_sql("CREATE TABLE other_reference (user_id INTEGER REFERENCES users(id))")
        self.connection.exec_driver_sql("INSERT INTO other_reference VALUES (1)")
        self.connection.commit()
        self.assertEqual(self.client.delete("/users/1").status_code, 500)
        self.db.rollback.assert_awaited_once()
        self.db.commit.assert_not_awaited()
        self.assertEqual(self.ids("users"), [1, 2])
        self.assertEqual(self.ids("verification_tokens"), [1, 2])
        self.assertEqual(self.ids("login_challenges"), [1, 2])
        self.assertEqual(self.ids("conversations"), [11, 22])
        self.assertEqual(self.ids("messages"), [101, 102, 201, 202])
        self.assertEqual(self.ids("unknown_questions"), [1, 2])
        self.assertEqual(self.ids("recruiter_contacts"), [1, 2])

    def test_foreign_key_conflict_returns_a_clear_error(self):
        class ForeignKeyViolation(Exception):
            sqlstate = "23503"

        def execute(query, params=None):
            if str(query).startswith("DELETE FROM users"):
                raise IntegrityError(str(query), params, ForeignKeyViolation())
            return self.connection.execute(query, params or {})

        self.db.execute.side_effect = execute
        response = self.client.delete("/users/1")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"], "User could not be deleted because related records remain")
        self.db.rollback.assert_awaited_once()
        self.assertEqual(self.ids("verification_tokens"), [1, 2])
        self.assertEqual(self.ids("conversations"), [11, 22])

    def test_only_owners_can_delete_users(self):
        self.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=2, role="user")
        self.assertEqual(self.client.delete("/users/1").status_code, 403)
        self.db.execute.assert_not_awaited()
        self.assertEqual(self.ids("users"), [1, 2])


class ConversationDeletionTests(unittest.TestCase):
    def setUp(self):
        UserDeletionTests.setUp(self)
        self.app.include_router(conversations.router)

    tearDown = UserDeletionTests.tearDown
    ids = UserDeletionTests.ids

    def test_deletes_conversation_and_related_data_only(self):
        self.assertEqual(self.client.delete("/conversations/11").status_code, 200)
        self.assertEqual(self.ids("conversations"), [22])
        self.assertEqual(self.ids("messages"), [201, 202])
        self.assertEqual(self.ids("unknown_questions"), [2])
        self.assertEqual(self.ids("recruiter_contacts"), [2])
        self.assertEqual(self.ids("users"), [1, 2])
        self.assertEqual(self.client.delete("/conversations/11").status_code, 404)

    def test_delete_is_owner_only(self):
        self.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=2, role="user")
        self.assertEqual(self.client.delete("/conversations/11").status_code, 403)
        self.db.execute.assert_not_awaited()

    def test_failed_delete_rolls_back_messages(self):
        self.connection.exec_driver_sql(
            "CREATE TABLE other_conversation_reference (conversation_id INTEGER REFERENCES conversations(id))"
        )
        self.connection.exec_driver_sql("INSERT INTO other_conversation_reference VALUES (11)")
        self.connection.commit()
        self.assertEqual(self.client.delete("/conversations/11").status_code, 500)
        self.db.rollback.assert_awaited_once()
        self.assertEqual(self.ids("messages"), [101, 102, 201, 202])
        self.assertEqual(self.ids("conversations"), [11, 22])


if __name__ == "__main__":
    unittest.main()
