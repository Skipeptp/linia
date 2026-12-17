from sqlalchemy import and_, or_, select

from app.models import Lesson, LessonParticipant, Slot, TutorStudent, User


async def get(db, slot_id, lock=False):
    query = select(Slot).where(Slot.id == slot_id, Slot.deleted_at.is_(None))
    return await db.scalar(query.with_for_update() if lock else query)


async def calendar(db, user, start, end, now):
    query = (
        select(Slot, User, Lesson)
        .join(User, User.id == Slot.tutor_id)
        .outerjoin(Lesson, and_(Lesson.slot_id == Slot.id, Lesson.status != "cancelled"))
        .where(Slot.deleted_at.is_(None), Slot.start_at < end, Slot.end_at > start)
        .order_by(Slot.start_at, Slot.id)
    )
    if user.role == "tutor":
        query = query.where(Slot.tutor_id == user.id)
    else:
        member = select(LessonParticipant.lesson_id).where(
            LessonParticipant.lesson_id == Lesson.id, LessonParticipant.user_id == user.id,
        ).exists()
        query = query.join(TutorStudent, and_(
            TutorStudent.tutor_id == Slot.tutor_id, TutorStudent.student_id == user.id,
        )).where(or_(and_(Lesson.id.is_(None), Slot.start_at > now), member))
    return (await db.execute(query)).all()
