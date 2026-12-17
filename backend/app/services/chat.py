from app.core.errors import fail
from app.core.security import now
from app.models import DirectMessage
from app.realtime import events
from app.repositories import chat
from app.repositories.user import link
from app.services.user import display_name


async def require_peer(db, user, other):
    tutor_id, student_id = (user.id, other) if user.role == "tutor" else (other, user.id)
    if not await link(db, tutor_id, student_id):
        fail(404, "Диалог не найден")


def present(message):
    return {"id": message.id, "sender_id": message.sender_id, "recipient_id": message.recipient_id,
            "text": message.text, "created_at": message.created_at, "read": message.read_at is not None}


async def dialogs(db, user):
    return {"items": [{"user_id": peer.id, "name": display_name(peer), "unread": unread, "last_text": text}
                      for peer, text, unread in await chat.dialogs(db, user)]}


async def messages(db, user, other, before):
    await require_peer(db, user, other)
    rows = await chat.direct_messages(db, user.id, other, before, 51)
    return {"items": [present(item) for item in reversed(rows[:50])],
            "next_before": rows[49].id if len(rows) > 50 else None}


async def send(db, user, other, data):
    await require_peer(db, user, other)
    message = DirectMessage(sender_id=user.id, recipient_id=other, text=data.text, created_at=now())
    db.add(message)
    notifications = events.record(db, "direct_message", [other], display_name(user), f"/chat/{user.id}")
    await db.commit()
    item = present(message)
    await events.publish_notifications(notifications)
    for recipient in [user.id, other]:
        await events.push(recipient, {"type": "direct.message", "item": item})
    return item


async def read(db, user, other):
    await require_peer(db, user, other)
    await chat.mark_read(db, user.id, other, now())
    await db.commit()
    return {"unread": 0}
