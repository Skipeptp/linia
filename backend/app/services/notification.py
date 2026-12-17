import asyncio
import logging
from datetime import timedelta

from sqlalchemy import and_, or_, select

from app.config import settings
from app.core.security import now
from app.database import Session
from app.models import Lesson
from app.realtime import events
from app.repositories import notification as notifications

logger = logging.getLogger(__name__)
PAGE_SIZE = 100


async def inbox(db, user, before):
    items = await notifications.inbox(db, user.id, before, PAGE_SIZE + 1)
    return {"items": [events.notification_view(item) for item in items[:PAGE_SIZE]],
            "next_before": items[PAGE_SIZE - 1].id if len(items) > PAGE_SIZE else None,
            "unread": await notifications.unread(db, user.id)}


async def read_all(db, user):
    await notifications.read_all(db, user.id, now())
    await db.commit()
    return {"unread": 0}


async def process_due(db):
    current = now()
    soon = current + timedelta(hours=1)
    due = (select(Lesson).where(
        Lesson.status == "planned",
        or_(Lesson.start_at <= current,
            and_(Lesson.start_at <= soon, Lesson.reminded_for.is_distinct_from(Lesson.start_at))),
    ).order_by(Lesson.start_at).limit(100).with_for_update(skip_locked=True))
    items, updated = [], set()
    for lesson in await db.scalars(due):
        recipients = events.lesson_users(lesson)
        if lesson.start_at <= current:
            lesson.status = "in_progress"
            updated.update(recipients)
            if current < lesson.end_at:
                items += events.record(db, "lesson_started", recipients, lesson.topic, f"/lessons/{lesson.id}")
        else:
            lesson.reminded_for = lesson.start_at
            items += events.record(db, "reminder", recipients, lesson.topic, "/schedule")
    await db.commit()
    await events.publish_notifications(items)
    await events.publish_schedule(updated)


async def poll():
    while True:
        try:
            async with Session() as db:
                await process_due(db)
        except Exception:
            logger.exception("Не удалось обновить напоминания")
        await asyncio.sleep(settings.reminder_interval_seconds)
