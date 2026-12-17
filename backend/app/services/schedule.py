from datetime import timedelta

from sqlalchemy.exc import IntegrityError

from app.core.deps import require_role
from app.core.errors import fail
from app.core.security import now
from app.realtime import events
from app.models import Lesson, LessonParticipant, Slot
from app.repositories import lesson as lessons, slot as slots
from app.repositories.user import link
from app.services import lesson as lesson_service
from app.services.user import display_name


def present(slot, tutor, lesson=None, current=None):
    return {"id": slot.id, "tutor_id": tutor.id, "tutor_name": display_name(tutor),
            "start": slot.start_at, "end": slot.end_at, "topic": slot.topic,
            "lesson": lesson_service.present(lesson, current) if lesson else None}


async def calendar(db, user, start, end):
    if not timedelta(0) < end - start <= timedelta(days=32):
        fail(422, "Выберите период до 32 дней")
    current = now()
    rows = await slots.calendar(db, user, start, end, current)
    return {"server_time": current, "items": [present(slot, tutor, lesson, current) for slot, tutor, lesson in rows]}


def validate_time(start, end):
    if end <= start:
        fail(422, "Конец слота должен быть позже начала")
    if start <= now():
        fail(422, "Укажите время в будущем")


async def commit_slot(db):
    try:
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        if getattr(error.orig, "sqlstate", None) == "23P01":
            fail(409, "Слот пересекается с другим слотом")
        raise


async def create(db, user, data):
    require_role(user, "tutor")
    validate_time(data.start, data.end)
    slot = Slot(tutor_id=user.id, start_at=data.start, end_at=data.end, topic=data.topic)
    db.add(slot)
    await commit_slot(db)
    await events.publish_schedule([user.id])
    return present(slot, user)


async def editable(db, user, slot_id):
    require_role(user, "tutor")
    slot = await slots.get(db, slot_id, lock=True)
    if not slot or slot.tutor_id != user.id:
        fail(404, "Слот не найден")
    if slot.start_at <= now():
        fail(409, "Слот уже начался")
    return slot, await lessons.for_slot(db, slot.id, lock=True)


async def update(db, user, slot_id, data):
    slot, lesson = await editable(db, user, slot_id)
    fields = data.model_dump(exclude_unset=True)
    if None in fields.values():
        fail(422, "Заполните время и тему")
    start = fields.get("start", slot.start_at)
    end = fields.get("end", slot.end_at)
    validate_time(start, end)
    slot.start_at, slot.end_at, slot.topic = start, end, fields.get("topic", slot.topic)
    if lesson:
        lesson.start_at, lesson.end_at, lesson.topic = slot.start_at, slot.end_at, slot.topic
    recipients = events.lesson_users(lesson) - {user.id} if lesson else set()
    items = events.record(db, "slot_changed", recipients, slot.topic, "/schedule")
    await commit_slot(db)
    await events.publish_notifications(items)
    await events.publish_schedule(recipients | {user.id})
    return present(slot, user, lesson)


async def remove(db, user, slot_id):
    slot, lesson = await editable(db, user, slot_id)
    slot.deleted_at = now()
    if lesson:
        lesson.status = "cancelled"
    recipients = events.lesson_users(lesson) - {user.id} if lesson else set()
    items = events.record(db, "slot_deleted", recipients, slot.topic, "/schedule")
    await db.commit()
    await events.publish_notifications(items)
    await events.publish_schedule(recipients | {user.id})


async def book(db, user, slot_id):
    require_role(user, "student")
    slot = await slots.get(db, slot_id, lock=True)
    if not slot or not await link(db, slot.tutor_id, user.id):
        fail(404, "Слот не найден")
    current = now()
    if slot.start_at <= current or await lessons.for_slot(db, slot.id):
        fail(409, "Слот уже занят или начался")
    lesson = Lesson(slot_id=slot.id, tutor_id=slot.tutor_id, start_at=slot.start_at,
                    end_at=slot.end_at, booked_at=current, topic=slot.topic,
                    participants=[LessonParticipant(user_id=user.id)])
    db.add(lesson)
    try:
        await db.flush()
        saved = await lessons.get(db, lesson.id, lock=True)
        items = events.record(db, "booking", [slot.tutor_id], slot.topic, "/schedule")
        await db.commit()
    except IntegrityError as error:
        await db.rollback()
        if getattr(error.orig, "sqlstate", None) == "23505":
            fail(409, "Слот уже занят")
        raise
    await events.publish_notifications(items)
    await events.publish_schedule([user.id, slot.tutor_id])
    return lesson_service.present(saved)
