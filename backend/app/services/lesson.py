from datetime import timedelta

from app.config import settings
from app.core.deps import require_role
from app.core.errors import fail
from app.core.security import now
from app.repositories import lesson as lessons, slot as slots
from app.repositories import subscription as subscriptions
from app.realtime import events
from app.realtime.manager import rooms
from app.services.user import display_name


def entry_at(lesson):
    return lesson.start_at - timedelta(minutes=settings.room_early_minutes)


def effective_status(lesson, current):
    if lesson.status == "planned" and current >= lesson.start_at:
        return "in_progress"
    return lesson.status


def can_enter(lesson, current):
    return lesson.status in lessons.ACTIVE and entry_at(lesson) <= current < lesson.end_at


def has_access(lesson, user):
    return lesson.tutor_id == user.id or any(item.user_id == user.id for item in lesson.participants)


async def own_lesson(db, user, lesson_id, lock=False):
    lesson = await lessons.get(db, lesson_id, lock=lock)
    if lesson is None or not has_access(lesson, user):
        fail(404, "Занятие не найдено")
    return lesson


def present(lesson, current=None):
    current = current or now()
    student = lesson.participants[0].user if lesson.participants else None
    return {"id": lesson.id, "slot_id": lesson.slot_id, "tutor_id": lesson.tutor_id,
            "student_id": student.id if student else None, "tutor_name": display_name(lesson.tutor),
            "student_name": display_name(student) if student else None, "start": lesson.start_at,
            "end": lesson.end_at, "topic": lesson.topic, "status": effective_status(lesson, current),
            "entry_at": entry_at(lesson), "can_enter": can_enter(lesson, current)}


async def cancel(db, user, lesson_id):
    existing = await own_lesson(db, user, lesson_id)
    await slots.get(db, existing.slot_id, lock=True)
    lesson = await own_lesson(db, user, lesson_id, lock=True)
    if lesson.status == "cancelled":
        return present(lesson)
    if lesson.status not in lessons.ACTIVE or lesson.start_at <= now():
        fail(409, "Отмена доступна до начала занятия")
    lesson.status = "cancelled"
    recipients = events.lesson_users(lesson)
    items = events.record(db, "cancellation", recipients - {user.id}, lesson.topic, "/schedule")
    await db.commit()
    await events.publish_notifications(items)
    await events.publish_schedule(recipients)
    return present(lesson)


async def complete(db, user, lesson_id):
    require_role(user, "tutor")
    lesson = await own_lesson(db, user, lesson_id, lock=True)
    if lesson.status == "completed":
        return completion_view(lesson)
    current = now()
    if lesson.status not in lessons.ACTIVE or lesson.start_at > current:
        fail(409, "Завершить можно только начавшееся занятие")
    if len(lesson.participants) != 1:
        fail(409, "Укажите участника индивидуального занятия")
    student_id = lesson.participants[0].user_id
    balance = await subscriptions.for_pair(db, lesson.tutor_id, student_id)
    lesson.debited = balance is not None and balance.balance > 0
    if lesson.debited:
        balance.balance -= 1
    lesson.balance_after = balance.balance if balance else 0
    lesson.status, lesson.completed_at = "completed", current
    await db.commit()
    async with rooms.lock(lesson_id):
        await rooms.close(lesson_id, 4409)
    await events.publish_schedule(events.lesson_users(lesson))
    return completion_view(lesson)


def completion_view(lesson):
    return {"lesson": present(lesson), "debited": bool(lesson.debited),
            "balance": lesson.balance_after or 0}


async def history(db, user, start, end, status, offset):
    from app.core.pagination import page

    filters = filters_for(user, start, end, status)
    items, next_offset = page(await lessons.history(db, filters, offset, 51), offset, 50)
    return {"items": [present(item) for item in items], "next_offset": next_offset,
            "summary": await lessons.history_summary(db, filters)}


def filters_for(user, start, end, status):
    if start is not None and end is not None and end <= start:
        fail(422, "Конец периода должен быть позже начала")
    return lessons.history_filters(user.id, start, end, status)


def csv_cell(text):
    return "'" + text if text and (text[0] in "=+-@\t\r\n" or text.lstrip().startswith(("=", "+", "-", "@"))) else text


async def history_csv(db, user, start, end, status):
    import csv
    from io import StringIO
    from zoneinfo import ZoneInfo

    rows = await lessons.history_csv_rows(db, filters_for(user, start, end, status))
    zone = ZoneInfo(user.profile.timezone)
    output = StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Начало", "Конец", "Тема", "Статус", "Репетитор", "Ученик"])
    for first, last, topic, state, tutor_first, tutor_last, student_first, student_last in rows:
        writer.writerow([first.astimezone(zone).isoformat(timespec="minutes"),
                         last.astimezone(zone).isoformat(timespec="minutes"), csv_cell(topic),
                         "Проведено" if state == "completed" else "Отменено",
                         csv_cell(f"{tutor_first} {tutor_last}"),
                         csv_cell(f"{student_first} {student_last}") if student_first else ""])
    return output.getvalue().encode("utf-8-sig")
