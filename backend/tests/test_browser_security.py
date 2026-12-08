import os
import time
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth.browser_security import (
    CSRF_COOKIE,
    _signature,
    install_browser_security,
    trusted_origins_from_env,
)


ORIGIN = "https://frontend.example"


class BrowserSecurityTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        install_browser_security(app, [ORIGIN])
        self.writes = []

        @app.post("/chat")
        async def write():
            self.writes.append(True)
            return {"ok": True}

        @app.get("/health")
        async def health():
            return {"ok": True}

        self.client = TestClient(app, base_url="https://frontend.example")

    def tearDown(self):
        self.client.close()

    def issue_token(self):
        response = self.client.get("/csrf-token")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        cookie = response.headers["set-cookie"]
        for attribute in ("HttpOnly", "Secure", "SameSite=strict", "Path=/"):
            self.assertIn(attribute, cookie)
        return response.json()["csrf_token"]

    def test_trusted_origin_and_matching_token_allow_write(self):
        token = self.issue_token()
        response = self.client.post("/chat", headers={"Origin": ORIGIN, "X-CSRF-Token": token})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.writes, [True])
        self.assertEqual(response.headers["access-control-allow-origin"], ORIGIN)
        self.assertEqual(response.headers["access-control-allow-credentials"], "true")
        self.assertEqual(self.client.get("/csrf-token").json()["csrf_token"], token)

    def test_rejects_missing_or_untrusted_origin_and_invalid_token(self):
        token = self.issue_token()
        for headers in (
            {"X-CSRF-Token": token},
            {"Origin": "https://evil.example", "X-CSRF-Token": token},
            {"Origin": ORIGIN},
            {"Origin": ORIGIN, "X-CSRF-Token": "bad"},
        ):
            with self.subTest(headers=headers):
                self.assertEqual(self.client.post("/chat", headers=headers).status_code, 403)
        self.client.cookies.clear()
        self.assertEqual(
            self.client.post("/chat", headers={"Origin": ORIGIN, "X-CSRF-Token": token}).status_code,
            403,
        )
        self.assertEqual(self.writes, [])
        self.assertEqual(self.client.get("/health").status_code, 200)

    def test_rejects_forged_and_expired_matching_cookie_and_header(self):
        expired_payload = f"{int(time.time()) - 3601}.nonce"
        for token in ("fake.nonce.signature", f"{expired_payload}.{_signature(expired_payload)}"):
            with self.subTest(token=token):
                self.client.cookies.set(CSRF_COOKIE, token, domain="frontend.example", path="/")
                response = self.client.post(
                    "/chat", headers={"Origin": ORIGIN, "X-CSRF-Token": token}
                )
                self.assertEqual(response.status_code, 403)
        self.assertEqual(self.writes, [])

    def test_rejects_untrusted_token_endpoint_and_cors_preflight(self):
        response = self.client.get("/csrf-token", headers={"Origin": "https://evil.example"})
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("set-cookie", response.headers)
        response = self.client.options("/chat", headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-csrf-token",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["access-control-allow-origin"], ORIGIN)
        response = self.client.options("/chat", headers={
            "Origin": "https://evil.example", "Access-Control-Request-Method": "POST"
        })
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("access-control-allow-origin", response.headers)

    def test_empty_allowlist_rejects_writes(self):
        app = FastAPI()
        install_browser_security(app, [])

        @app.post("/write")
        async def write():
            return {"ok": True}

        with TestClient(app, base_url="https://frontend.example") as client:
            token = client.get("/csrf-token").json()["csrf_token"]
            self.assertEqual(client.post(
                "/write", headers={"Origin": ORIGIN, "X-CSRF-Token": token}
            ).status_code, 403)


class TrustedOriginsTests(unittest.TestCase):
    def test_origins_are_explicit_and_validated(self):
        with patch.dict(os.environ, {"TRUSTED_ORIGINS": "https://example.com, http://localhost:3000"}):
            self.assertEqual(trusted_origins_from_env(), ["https://example.com", "http://localhost:3000"])
        for invalid in ("*", "https://example.com/", "http://example.com", "https://u@example.com"):
            with self.subTest(invalid=invalid), patch.dict(os.environ, {"TRUSTED_ORIGINS": invalid}):
                with self.assertRaises(RuntimeError):
                    trusted_origins_from_env()


if __name__ == "__main__":
    unittest.main()
