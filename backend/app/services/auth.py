from collections import defaultdict, deque
from datetime import timedelta
from secrets import choice
from time import monotonic
from uuid import uuid4

from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.core.errors import fail
from app.core.security import claims, dummy_hash, hash_password, now, verify_password
from app.models import LoginSession, Profile, User
from app.repositories import user as users

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
attempts: dict[str, deque[float]] = defaultdict(deque)


def generate_code():
    return "".join(choice(CODE_ALPHABET) for _ in range(8))


def check_rate_limit(address):
    current = monotonic()
    cutoff = current - 60
    if len(attempts) >= 1000:
        for key in list(attempts):
            if attempts[key][-1] <= cutoff:
                del attempts[key]
        if len(attempts) >= 1000 and address not in attempts:
            fail(429, "Слишком много попыток. Повторите через минуту")
    queue = attempts[address]
    while queue and queue[0] <= cutoff:
        queue.popleft()
    if len(queue) >= 10:
        fail(429, "Слишком много попыток. Повторите через минуту")
    queue.append(current)


def new_session(db, user):
    login = LoginSession(id=uuid4(), user_id=user.id, refresh_id=uuid4(),
                         expires_at=now() + timedelta(days=settings.refresh_ttl_days))
    db.add(login)
    return login


async def register(db, data):
    password_hash = await hash_password(data.password)
    email = data.email.casefold()
    for _ in range(5):
        user = User(email=email, password_hash=password_hash, role=data.role, code=generate_code(),
                    profile=Profile(first_name=data.first_name, last_name=data.last_name,
                                    timezone=settings.default_timezone))
        db.add(user)
        try:
            await db.flush()
            login = new_session(db, user)
            await db.commit()
            return user, login
        except IntegrityError:
            await db.rollback()
            if await users.by_email(db, email):
                fail(409, "Этот email уже используется")
    fail(503, "Не удалось создать код. Повторите регистрацию")


async def sign_in(db, data, address):
    check_rate_limit(address)
    user = await users.by_email(db, data.email.casefold(), lock=True)
    if not await verify_password(data.password, user.password_hash if user else dummy_hash) or not user:
        fail(401, "Неверный email или пароль")
    login = new_session(db, user)
    await db.commit()
    return user, login


async def refresh(db, token):
    user_id, session_id, token_id = claims(token, "refresh")
    login = await users.login_session(db, session_id, lock=True)
    if not login or login.user_id != user_id or login.refresh_id != token_id or login.expires_at <= now():
        fail(401, "Сессия истекла. Войдите снова")
    login.refresh_id = uuid4()
    await db.commit()
    return login


async def sign_out(db, refresh_token, access_token):
    from fastapi import HTTPException

    for token, kind in ((refresh_token, "refresh"), (access_token, "access")):
        try:
            user_id, session_id, token_id = claims(token, kind)
        except HTTPException:
            continue
        login = await users.login_session(db, session_id, lock=True)
        if login and login.user_id == user_id and (kind == "access" or login.refresh_id == token_id):
            await db.delete(login)
    await db.commit()


async def change_password(db, user, data):
    locked = await db.get(User, user.id, populate_existing=True, with_for_update=True)
    if not await verify_password(data.current_password, locked.password_hash):
        fail(422, "Текущий пароль введён неверно")
    locked.password_hash = await hash_password(data.new_password)
    await users.revoke_sessions(db, locked.id)
    login = new_session(db, locked)
    await db.commit()
    return login
