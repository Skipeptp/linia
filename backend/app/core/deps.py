from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie

from app.core.errors import fail
from app.core.security import ACCESS, allowed_origin, claims, now
from app.database import session
from app.models import User
from app.repositories.user import login_session

DB = Annotated[object, Depends(session)]
cookie = APIKeyCookie(name=ACCESS, auto_error=False)


async def browser_origin(request: Request):
    if request.method not in {"GET", "HEAD", "OPTIONS"} and not allowed_origin(request):
        fail(403, "Этот сайт не может изменить данные")


async def user_from_cookie(db, token):
    user_id, session_id, _ = claims(token, "access")
    login = await login_session(db, session_id)
    if not login or login.user_id != user_id or login.expires_at <= now():
        fail(401, "Войдите в аккаунт")
    user = await db.get(User, user_id)
    if not user:
        fail(401, "Войдите в аккаунт")
    return user


async def current_user(db: DB, token: Annotated[str | None, Depends(cookie)]):
    return await user_from_cookie(db, token)


CurrentUser = Annotated[User, Depends(current_user)]


def require_role(user, role):
    if user.role != role:
        fail(403, "Действие недоступно для вашей роли")
