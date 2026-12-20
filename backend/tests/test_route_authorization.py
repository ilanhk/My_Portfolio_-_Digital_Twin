import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.messages import messages
from app.projects import projects
from app.users import users


def user(user_id, role="user"):
    return SimpleNamespace(
        id=user_id,
        role=role,
        full_name="Test user",
        email="user@example.invalid",
        company="Original",
        job_title=None,
        hiring_for=None,
        notes=None,
    )


class RouteAuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(users.router)
        self.app.include_router(messages.router)
        self.app.include_router(projects.router)
        self.db = Mock()
        self.db.execute = AsyncMock()
        self.db.scalar = AsyncMock(return_value=None)
        self.db.commit = AsyncMock()
        self.db.rollback = AsyncMock()
        self.app.dependency_overrides[get_db] = lambda: self.db
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()

    def login(self, current_user):
        self.app.dependency_overrides[get_current_user] = lambda: current_user

    def result(self, *, first=None, rows=()):
        result = Mock()
        result.first.return_value = first
        result.fetchone.return_value = first
        result.fetchall.return_value = rows
        self.db.execute.return_value = result

    def test_anonymous_cannot_read_private_routes_or_delete_image(self):
        for method, path in (
            ("get", "/users/1"),
            ("get", "/messages/"),
            ("get", "/messages/owner/1"),
            ("delete", "/projects/1/images/1"),
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.request(method, path).status_code, 401)
        self.db.execute.assert_not_awaited()

    def test_users_cannot_read_or_update_another_account(self):
        self.login(user(1))
        self.assertEqual(self.client.get("/users/2").status_code, 404)
        self.assertEqual(self.client.put("/users/2", json={"company": "New"}).status_code, 404)
        self.db.execute.assert_not_awaited()
        self.db.commit.assert_not_awaited()

    def test_user_can_update_only_supplied_profile_fields(self):
        current_user = user(1)
        self.login(current_user)
        response = self.client.put("/users/1", json={"job_title": "Engineer"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["job_title"], "Engineer")
        self.assertEqual(response.json()["company"], "Original")
        self.db.commit.assert_awaited_once()
        self.assertEqual(self.client.put("/users/1", json={"role": "owner"}).status_code, 422)

    def test_user_can_update_full_name(self):
        current_user = user(1)
        self.login(current_user)
        response = self.client.put("/users/1", json={"full_name": "  Updated Name  "})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["full_name"], "Updated Name")
        self.assertEqual(current_user.full_name, "Updated Name")
        self.db.commit.assert_awaited_once()

    def test_invalid_full_name_is_rejected(self):
        self.login(user(1))
        for value in ("", "   ", None, "a" * 256):
            with self.subTest(value=value):
                self.assertEqual(self.client.put("/users/1", json={"full_name": value}).status_code, 422)
        self.db.commit.assert_not_awaited()

    def test_email_change_keeps_old_address_until_verified(self):
        current_user = user(1)
        current_user.password_hash = "hashed"
        self.login(current_user)
        with patch("app.users.users.password_hasher.verify", return_value=True), \
             patch("app.users.users.send_email_verification_email", new_callable=AsyncMock) as send:
            response = self.client.put("/users/1", json={
                "full_name": "New Name", "email": "new@example.com", "current_password": "correct",
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "user@example.invalid")
        self.assertEqual(response.json()["full_name"], "New Name")
        send.assert_awaited_once()
        self.assertEqual(send.await_args.args[0], "new@example.com")
        self.db.commit.assert_awaited_once()

    def test_email_change_requires_current_password(self):
        current_user = user(1)
        current_user.password_hash = "hashed"
        self.login(current_user)
        with patch("app.users.users.password_hasher.verify", return_value=False), \
             patch("app.users.users.send_email_verification_email", new_callable=AsyncMock) as send:
            response = self.client.put("/users/1", json={
                "email": "new@example.com", "current_password": "wrong",
            })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(current_user.email, "user@example.invalid")
        self.db.commit.assert_not_awaited()
        send.assert_not_awaited()

    def test_email_change_rejects_existing_address(self):
        current_user = user(1)
        current_user.password_hash = "hashed"
        self.login(current_user)
        self.db.scalar.return_value = 2
        with patch("app.users.users.password_hasher.verify", return_value=True), \
             patch("app.users.users.send_email_verification_email", new_callable=AsyncMock) as send:
            response = self.client.put("/users/1", json={
                "email": "new@example.com", "current_password": "correct",
            })
        self.assertEqual(response.status_code, 409)
        self.db.commit.assert_not_awaited()
        send.assert_not_awaited()

    def test_email_delivery_failure_does_not_save_profile(self):
        current_user = user(1)
        current_user.password_hash = "hashed"
        self.login(current_user)
        with patch("app.users.users.password_hasher.verify", return_value=True), \
             patch("app.users.users.send_email_verification_email", new_callable=AsyncMock, side_effect=RuntimeError("delivery error")):
            response = self.client.put("/users/1", json={
                "full_name": "New Name", "email": "new@example.com", "current_password": "correct",
            })
        self.assertEqual(response.status_code, 502)
        self.assertEqual(current_user.full_name, "Test user")
        self.db.commit.assert_not_awaited()
        self.db.rollback.assert_awaited_once()

    def test_owner_user_list_excludes_password_hash(self):
        self.login(user(1, "owner"))
        self.result()
        self.assertEqual(self.client.get("/users/").status_code, 200)
        query = str(self.db.execute.await_args.args[0]).lower()
        self.assertNotIn("password_hash", query)
        self.assertNotIn("select *", query)

    def test_current_user_includes_role(self):
        for role in ("owner", "user", None):
            with self.subTest(role=role):
                self.login(user(1, role))
                response = self.client.get("/users/me")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["role"], role)

    def test_project_reads_serialize_database_rows(self):
        from sqlalchemy import text

        engine = create_engine("sqlite://")
        try:
            with engine.connect() as connection:
                row = connection.execute(text(
                    "SELECT 1 AS id, 'Project' AS title, NULL AS image_id, "
                    "NULL AS image_url, NULL AS image_alt_text, NULL AS image_sort_order"
                )).first()
            self.result(first=row, rows=[row])
            project = {"id": 1, "title": "Project", "images": []}
            self.assertEqual(self.client.get("/projects/").json(), [project])
            self.assertEqual(self.client.get("/projects/1").json(), project)
        finally:
            engine.dispose()

    def test_message_queries_are_scoped_to_logged_in_user(self):
        self.login(user(1))
        for method, path, body in (
            ("post", "/messages/", {"conversation_id": 8, "content": "hello"}),
            ("get", "/messages/9", None),
            ("put", "/messages/9", {"content": "updated"}),
            ("delete", "/messages/9", None),
        ):
            with self.subTest(method=method):
                self.result()
                response = self.client.request(method, path, json=body)
                self.assertEqual(response.status_code, 404)
                query, params = self.db.execute.await_args.args
                self.assertIn("user_id = :user_id", str(query))
                self.assertEqual(params["user_id"], 1)
        self.db.commit.assert_not_awaited()

    def test_message_list_only_queries_own_conversations(self):
        self.login(user(1))
        self.result()
        self.assertEqual(self.client.get("/messages/").status_code, 200)
        query, params = self.db.execute.await_args.args
        self.assertIn("c.user_id = :user_id", str(query))
        self.assertEqual(params["user_id"], 1)

    def test_owner_only_routes_reject_user_and_allow_owner(self):
        self.login(user(1))
        self.assertEqual(self.client.get("/messages/owner/8").status_code, 403)
        self.assertEqual(self.client.delete("/projects/1/images/1").status_code, 403)
        self.db.execute.assert_not_awaited()

        self.login(user(2, "owner"))
        self.result()
        self.assertEqual(self.client.get("/messages/owner/8").status_code, 200)
        self.assertEqual(self.db.execute.await_args.args[1], {"conversation_id": 8})
        self.assertEqual(self.client.delete("/projects/1/images/1").status_code, 404)


class ProjectImageReadTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.connection = self.engine.connect()
        for statement in (
            "CREATE TABLE projects (id INTEGER PRIMARY KEY, title TEXT)",
            "CREATE TABLE project_images (id INTEGER PRIMARY KEY, project_id INTEGER, "
            "image_url TEXT, alt_text TEXT, sort_order INTEGER)",
            "INSERT INTO projects VALUES (1, 'First'), (2, 'Empty'), (3, 'Other')",
            "INSERT INTO project_images VALUES "
            "(9, 1, 'third.jpg', 'Third', 2), "
            "(5, 1, 'second.jpg', NULL, 1), "
            "(2, 1, 'first.jpg', 'First', 1), "
            "(8, 3, 'other.jpg', 'Other', 0)",
        ):
            self.connection.exec_driver_sql(statement)
        self.connection.commit()
        connection = self.connection

        class Database:
            async def execute(self, query, params=None):
                return connection.execute(query, params or {})

        self.app = FastAPI()
        self.app.include_router(projects.router)
        self.app.dependency_overrides[get_db] = lambda: Database()
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.connection.close()
        self.engine.dispose()

    def test_list_and_detail_include_ordered_images(self):
        expected = [
            {"id": 2, "image_url": "first.jpg", "alt_text": "First", "sort_order": 1},
            {"id": 5, "image_url": "second.jpg", "alt_text": None, "sort_order": 1},
            {"id": 9, "image_url": "third.jpg", "alt_text": "Third", "sort_order": 2},
        ]
        response = self.client.get("/projects/")
        self.assertEqual(response.status_code, 200)
        by_id = {project["id"]: project for project in response.json()}
        self.assertEqual(by_id[1]["images"], expected)
        self.assertEqual(by_id[2]["images"], [])
        self.assertEqual([image["id"] for image in by_id[3]["images"]], [8])
        self.assertEqual(self.client.get("/projects/1").json(), by_id[1])
        self.assertEqual(self.client.get("/projects/2").json(), by_id[2])
        self.assertEqual(self.client.get("/projects/999").status_code, 404)

    def test_project_pagination_keeps_all_images(self):
        first = self.client.get("/projects/?limit=1&offset=0").json()
        second = self.client.get("/projects/?limit=1&offset=1").json()
        last = self.client.get("/projects/?limit=1&offset=2").json()
        self.assertEqual([project["id"] for project in first], [1])
        self.assertEqual([image["id"] for image in first[0]["images"]], [2, 5, 9])
        self.assertEqual([project["id"] for project in second], [2])
        self.assertEqual(second[0]["images"], [])
        self.assertEqual([project["id"] for project in last], [3])
        self.assertEqual(self.client.get("/projects/?limit=1&offset=3").json(), [])

    def test_default_project_limit_counts_projects(self):
        for project_id in range(4, 56):
            self.connection.exec_driver_sql(
                "INSERT INTO projects (id, title) VALUES (?, ?)", (project_id, f"Project {project_id}")
            )
        self.connection.commit()
        first = self.client.get("/projects/").json()
        second = self.client.get("/projects/?offset=50").json()
        self.assertEqual(len(first), 50)
        self.assertEqual([project["id"] for project in second], [51, 52, 53, 54, 55])
        self.assertEqual(len(first[0]["images"]), 3)


class UserPaginationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.connection = self.engine.connect()
        self.connection.exec_driver_sql(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, full_name TEXT, "
            "company TEXT, job_title TEXT, hiring_for TEXT, notes TEXT, role TEXT, password_hash TEXT)"
        )
        for user_id in range(1, 56):
            self.connection.exec_driver_sql(
                "INSERT INTO users (id, email, full_name, password_hash) VALUES (?, ?, ?, ?)",
                (user_id, f"user{user_id}@example.invalid", f"User {user_id}", "secret"),
            )
        self.connection.commit()
        connection = self.connection

        class Database:
            async def execute(self, query, params):
                return connection.execute(query, params)

        self.app = FastAPI()
        self.app.include_router(users.router)
        self.app.dependency_overrides[get_db] = lambda: Database()
        self.app.dependency_overrides[get_current_user] = lambda: user(1, "owner")
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.connection.close()
        self.engine.dispose()

    def test_users_are_paginated_in_id_order_without_passwords(self):
        first = self.client.get("/users/").json()
        second = self.client.get("/users/?limit=3&offset=50").json()
        self.assertEqual(len(first), 50)
        self.assertEqual([item["id"] for item in second], [51, 52, 53])
        self.assertTrue(all("password_hash" not in item for item in first))
        self.assertEqual(self.client.get("/users/?offset=55").json(), [])


class MessageIsolationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        self.connection = self.engine.connect()
        for statement in (
            "CREATE TABLE conversations (id INTEGER PRIMARY KEY, user_id INTEGER)",
            "CREATE TABLE messages (id INTEGER PRIMARY KEY, conversation_id INTEGER NOT NULL, "
            "role TEXT NOT NULL, content TEXT NOT NULL, updated_at TEXT)",
            "INSERT INTO conversations VALUES (1, 1), (2, 2), (3, NULL)",
            "INSERT INTO messages (id, conversation_id, role, content) VALUES "
            "(1, 1, 'user', 'mine'), (2, 2, 'user', 'other'), (3, 3, 'user', 'guest')",
        ):
            self.connection.exec_driver_sql(statement)
        self.connection.commit()

        connection = self.connection

        class Database:
            async def execute(self, query, params):
                return connection.execute(query, params)

            async def commit(self):
                connection.commit()

        self.app = FastAPI()
        self.app.include_router(messages.router)
        self.app.dependency_overrides[get_db] = lambda: Database()
        self.app.dependency_overrides[get_current_user] = lambda: user(1)
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.connection.close()
        self.engine.dispose()

    def test_real_queries_isolate_users_and_allow_owner_read(self):
        self.assertEqual([m["content"] for m in self.client.get("/messages/").json()], ["mine"])
        self.assertEqual(self.client.get("/messages/2").status_code, 404)
        self.assertEqual(self.client.put("/messages/2", json={"content": "changed"}).status_code, 404)
        self.assertEqual(self.client.delete("/messages/2").status_code, 404)
        self.assertEqual(
            self.client.post("/messages/", json={"conversation_id": 2, "content": "no"}).status_code,
            404,
        )
        self.assertEqual(
            self.client.post("/messages/", json={"conversation_id": 1, "content": "yes"}).status_code,
            200,
        )
        self.assertEqual(self.client.put("/messages/1", json={"content": "changed"}).status_code, 200)
        self.assertEqual(self.client.delete("/messages/1").status_code, 200)
        self.assertEqual(self.client.get("/messages/owner/3").status_code, 403)
        self.app.dependency_overrides[get_current_user] = lambda: user(9, "owner")
        self.assertEqual(self.client.get("/messages/owner/3").json()[0]["content"], "guest")
        self.assertEqual(
            self.connection.exec_driver_sql("SELECT content FROM messages WHERE id = 2").scalar_one(),
            "other",
        )


if __name__ == "__main__":
    unittest.main()
