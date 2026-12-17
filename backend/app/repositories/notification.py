from sqlalchemy import func, select, update

from app.models import Notification


async def inbox(db, user_id, before, limit):
    query = select(Notification).where(Notification.recipient_id == user_id)
    if before is not None:
        query = query.where(Notification.id < before)
    return list(await db.scalars(query.order_by(Notification.id.desc()).limit(limit)))


async def unread(db, user_id):
    return await db.scalar(select(func.count(Notification.id)).where(
        Notification.recipient_id == user_id, Notification.read_at.is_(None),
    ))


async def read_all(db, user_id, current):
    await db.execute(update(Notification).where(Notification.recipient_id == user_id,
                                                Notification.read_at.is_(None)).values(read_at=current))
