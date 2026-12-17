from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import URL

from app.config import settings
from app.core.errors import fail

ACCESS = "linia_access"
REFRESH = "linia_refresh"
AUTH_PATH = "/api/v1/auth"
hasher = PasswordHasher()
dummy_hash = hasher.hash("dummy-password")


async def hash_password(value):
    return await run_in_threadpool(hasher.hash, value)


async def verify_password(value, expected):
    try:
        return await run_in_threadpool(hasher.verify, expected, value)
    except VerifyMismatchError:
        return False


def now():
    return datetime.now(UTC)


def claims(token, kind):
    try:
        data = jwt.decode(token or "", settings.secret_key, algorithms=["HS256"],
                          options={"require": ["exp", "sub", "sid", "jti", "kind"]})
        if data["kind"] == kind:
            return int(data["sub"]), UUID(data["sid"]), UUID(data["jti"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        pass
    fail(401, "Войдите в аккаунт")


def set_tokens(response, login):
    issued = now()
    cookies = [
        (ACCESS, "access", uuid4(), issued + timedelta(minutes=settings.access_ttl_minutes), "/"),
        (REFRESH, "refresh", login.refresh_id, login.expires_at, AUTH_PATH),
    ]
    for name, kind, token_id, expires, path in cookies:
        value = jwt.encode({"sub": str(login.user_id), "sid": str(login.id),
                            "jti": str(token_id), "kind": kind, "exp": expires},
                           settings.secret_key, algorithm="HS256")
        response.set_cookie(name, value, max_age=max(0, int((expires - issued).total_seconds())),
                            httponly=True, secure=settings.cookie_secure, samesite="strict", path=path)


def clear_tokens(response):
    response.delete_cookie(ACCESS, httponly=True, secure=settings.cookie_secure, samesite="strict")
    response.delete_cookie(REFRESH, path=AUTH_PATH, httponly=True,
                           secure=settings.cookie_secure, samesite="strict")


def allowed_origin(connection):
    origin = connection.headers.get("origin")
    if origin is None or origin in settings.origins:
        return True
    parsed = URL(origin)
    return parsed.scheme in {"http", "https"} and parsed.netloc == connection.url.netloc
