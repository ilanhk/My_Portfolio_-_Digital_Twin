import hashlib
import hmac
import os
import secrets
import time
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth.utils.security import SECRET_KEY

CSRF_COOKIE = "__Host-csrf"
CSRF_MAX_AGE = 3600
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def trusted_origins_from_env() -> list[str]:
    raw = os.getenv("TRUSTED_ORIGINS", "")
    origins = []
    for item in raw.split(","):
        origin = item.strip()
        if not origin:
            continue
        parts = urlsplit(origin)
        if (
            parts.scheme not in ("http", "https")
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or parts.path
            or parts.query
            or parts.fragment
            or origin != f"{parts.scheme}://{parts.netloc}"
        ):
            raise RuntimeError(f"Invalid trusted origin: {origin!r}")
        if parts.scheme != "https" and parts.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise RuntimeError("Trusted origins must use HTTPS except on localhost")
        try:
            _ = parts.port
        except ValueError as exc:
            raise RuntimeError(f"Invalid trusted origin: {origin!r}") from exc
        origins.append(origin)
    return origins


def _signature(payload: str) -> str:
    return hmac.new(SECRET_KEY.encode(), f"csrf:{payload}".encode(), hashlib.sha256).hexdigest()


def _new_token() -> str:
    payload = f"{int(time.time())}.{secrets.token_urlsafe(32)}"
    return f"{payload}.{_signature(payload)}"


def _valid_token(token: str) -> bool:
    if len(token) > 160 or not token.isascii():
        return False
    parts = token.split(".")
    if len(parts) != 3 or not parts[0].isdigit():
        return False
    timestamp = int(parts[0])
    now = int(time.time())
    if timestamp > now or now - timestamp > CSRF_MAX_AGE:
        return False
    payload = f"{parts[0]}.{parts[1]}"
    return hmac.compare_digest(parts[2], _signature(payload))


def install_browser_security(app: FastAPI, trusted_origins: list[str]) -> None:
    @app.get("/csrf-token", include_in_schema=True)
    async def csrf_token(request: Request, response: Response):
        origin = request.headers.get("origin")
        if origin is not None and origin not in trusted_origins:
            return JSONResponse(status_code=403, content={"detail": "Origin not allowed"})
        token = request.cookies.get(CSRF_COOKIE, "")
        if not _valid_token(token):
            token = _new_token()
        response.set_cookie(
            CSRF_COOKIE,
            token,
            max_age=CSRF_MAX_AGE,
            secure=True,
            httponly=True,
            samesite="strict",
            path="/",
        )
        response.headers["Cache-Control"] = "no-store"
        return {"csrf_token": token}

    @app.middleware("http")
    async def protect_writes(request: Request, call_next):
        if request.method not in SAFE_METHODS:
            if request.headers.get("origin") not in trusted_origins:
                return JSONResponse(status_code=403, content={"detail": "Origin not allowed"})
            cookie = request.cookies.get(CSRF_COOKIE, "")
            header = request.headers.get("x-csrf-token", "")
            if not _valid_token(cookie) or not header.isascii() or not hmac.compare_digest(cookie, header):
                return JSONResponse(status_code=403, content={"detail": "Invalid CSRF token"})
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=trusted_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )
