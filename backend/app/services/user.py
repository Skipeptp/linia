from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.core.errors import fail
from app.media import storage
from app.models import Profile
from app.realtime import events
from app.repositories import user as users


def display_name(user):
    return f"{user.profile.first_name} {user.profile.last_name}"


def avatar_url(user):
    return f"/api/v1/users/{user.id}/avatar" if user.profile.avatar else None


def profile(user):
    data = user.profile
    return {"id": user.id, "email": user.email, "role": user.role, "code": user.code,
            "first_name": data.first_name, "last_name": data.last_name, "timezone": data.timezone,
            "subjects": data.subjects, "bio": data.bio, "grade": data.grade, "avatar_url": avatar_url(user)}


async def update_profile(db, user, update):
    fields = update.model_dump(exclude_unset=True)
    if any(value is None and key != "grade" for key, value in fields.items()):
        fail(422, "Заполните поля профиля")
    forbidden = {"grade"} if user.role == "tutor" else {"subjects", "bio"}
    if forbidden.intersection(fields):
        fail(422, "Это поле недоступно для вашей роли")
    if "email" in fields:
        user.email = fields.pop("email").casefold()
    for key, value in fields.items():
        setattr(user.profile, key, value)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        fail(409, "Этот email уже используется")
    return profile(user)


def make_avatar(data):
    try:
        with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as opened:
            if opened.width * opened.height > 16_000_000:
                fail(413, "Изображение слишком большое")
            image = ImageOps.exif_transpose(opened).convert("RGBA")
            image.thumbnail((256, 256))
            output = BytesIO()
            image.save(output, "PNG")
            return storage.save_bytes(output.getvalue(), ".png")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        fail(415, "Выберите изображение PNG, JPEG или WebP")


async def set_avatar(db, user, file):
    limit = settings.max_file_mb * 1024**2
    data = await file.read(limit + 1)
    if len(data) > limit:
        fail(413, "Файл слишком большой")
    current = await db.get(Profile, user.id, populate_existing=True, with_for_update=True)
    previous = current.avatar
    current.avatar = key = await run_in_threadpool(make_avatar, data)
    try:
        await db.commit()
    except Exception:
        storage.delete(key)
        raise
    storage.delete(previous)
    return profile(user)


async def connect(db, user, code):
    other = await users.by_code(db, code)
    if not other:
        fail(404, "Пользователь с таким кодом не найден")
    if user.role == other.role:
        fail(422, "Связь возможна между учеником и репетитором")
    tutor, student = (user, other) if user.role == "tutor" else (other, user)
    relation, created = await users.ensure_link(db, tutor.id, student.id)
    items = events.record(db, "connected", [other.id], display_name(user), "/connections") if created else []
    await db.commit()
    await events.publish_notifications(items)
    if created:
        await events.publish_schedule([tutor.id, student.id])
    return {"id": relation.id, "tutor_id": relation.tutor_id, "student_id": relation.student_id,
            "status": relation.status}
