from fastapi.encoders import jsonable_encoder

from app.config import NOTIFICATION_TEXT
from app.core.security import now
from app.models import Notification
from app.realtime.manager import users


def record(db, kind, recipients, title, url):
    items = [Notification(recipient_id=user_id, kind=kind, text=NOTIFICATION_TEXT[kind].format(title=title),
                          url=url, created_at=now()) for user_id in set(recipients)]
    db.add_all(items)
    return items


def notification_view(item):
    return {"id": item.id, "kind": item.kind, "text": item.text, "url": item.url,
            "created_at": item.created_at, "read": item.read_at is not None}


async def push(user_id, event):
    async with users.lock(user_id):
        await users.publish(user_id, jsonable_encoder(event))


async def publish_notifications(items):
    for item in items:
        await push(item.recipient_id, {"type": "notification", "item": notification_view(item)})


async def publish_schedule(recipients):
    for recipient in set(recipients):
        await push(recipient, {"type": "schedule.changed"})


def lesson_users(lesson):
    return {lesson.tutor_id, *(item.user_id for item in lesson.participants)}
