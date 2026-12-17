from sqlalchemy import and_, func, or_, select, update

from app.models import ChatMessage, DirectMessage, TutorStudent, User


async def room_messages(db, lesson_id):
    return list(await db.scalars(select(ChatMessage).where(
        ChatMessage.lesson_id == lesson_id,
    ).order_by(ChatMessage.id)))


async def room_message(db, lesson_id, sender_id, op_id):
    return await db.scalar(select(ChatMessage).where(
        ChatMessage.lesson_id == lesson_id, ChatMessage.sender_id == sender_id, ChatMessage.op_id == op_id,
    ))


def pair(first, second):
    return or_(and_(DirectMessage.sender_id == first, DirectMessage.recipient_id == second),
               and_(DirectMessage.sender_id == second, DirectMessage.recipient_id == first))


async def dialogs(db, user):
    own = TutorStudent.tutor_id if user.role == "tutor" else TutorStudent.student_id
    peer = TutorStudent.student_id if user.role == "tutor" else TutorStudent.tutor_id
    last = (select(DirectMessage.text).where(pair(user.id, User.id)).correlate(User)
            .order_by(DirectMessage.id.desc()).limit(1).scalar_subquery())
    latest = (select(DirectMessage.id).where(pair(user.id, User.id)).correlate(User)
              .order_by(DirectMessage.id.desc()).limit(1).scalar_subquery())
    unread = (select(func.count(DirectMessage.id)).where(
        DirectMessage.sender_id == User.id, DirectMessage.recipient_id == user.id,
        DirectMessage.read_at.is_(None),
    ).correlate(User).scalar_subquery())
    query = (select(User, last, unread).join(TutorStudent, User.id == peer).where(own == user.id)
             .order_by(latest.desc().nulls_last(), User.id))
    return (await db.execute(query)).all()


async def direct_messages(db, user_id, peer_id, before, limit):
    query = select(DirectMessage).where(pair(user_id, peer_id))
    if before is not None:
        query = query.where(DirectMessage.id < before)
    return list(await db.scalars(query.order_by(DirectMessage.id.desc()).limit(limit)))


async def mark_read(db, user_id, peer_id, current):
    await db.execute(update(DirectMessage).where(
        DirectMessage.recipient_id == user_id, DirectMessage.sender_id == peer_id, DirectMessage.read_at.is_(None),
    ).values(read_at=current))
