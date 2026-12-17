from sqlalchemy import or_, select

from app.models import Lesson, LessonParticipant

ACTIVE = ("planned", "in_progress")


def belongs_to(user_id):
    return or_(Lesson.tutor_id == user_id, select(LessonParticipant.lesson_id).where(
        LessonParticipant.lesson_id == Lesson.id, LessonParticipant.user_id == user_id,
    ).correlate(Lesson).exists())


async def get(db, lesson_id, lock=False):
    query = select(Lesson).where(Lesson.id == lesson_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return await db.scalar(query)


async def for_slot(db, slot_id, lock=False):
    query = select(Lesson).where(Lesson.slot_id == slot_id, Lesson.status.in_(ACTIVE))
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return await db.scalar(query)


def history_filters(user_id, start=None, end=None, status=None):
    query = [belongs_to(user_id), Lesson.status.in_(("completed", "cancelled"))]
    if start is not None:
        query.append(Lesson.start_at >= start)
    if end is not None:
        query.append(Lesson.start_at < end)
    if status:
        query.append(Lesson.status == status)
    return query


async def history(db, filters, offset, limit):
    query = select(Lesson).where(*filters).order_by(Lesson.start_at.desc(), Lesson.id.desc())
    return list(await db.scalars(query.offset(offset).limit(limit)))


async def history_summary(db, filters):
    from sqlalchemy import func

    completed = Lesson.status == "completed"
    seconds = func.extract("epoch", Lesson.end_at - Lesson.start_at)
    row = (await db.execute(select(
        func.count().filter(completed),
        func.coalesce(func.sum(seconds).filter(completed), 0),
        func.count().filter(Lesson.status == "cancelled"),
    ).where(*filters))).one()
    students = await db.scalar(select(func.count(func.distinct(LessonParticipant.user_id)))
                               .select_from(Lesson).join(LessonParticipant).where(*filters, completed))
    return {"completed": row[0], "hours": round(float(row[1]) / 3600, 2),
            "active_students": students, "cancelled": row[2]}


async def history_csv_rows(db, filters):
    from sqlalchemy.orm import aliased
    from app.models import Profile

    tutor, student = aliased(Profile), aliased(Profile)
    participant = (select(LessonParticipant.user_id).where(LessonParticipant.lesson_id == Lesson.id)
                   .order_by(LessonParticipant.user_id).limit(1).correlate(Lesson).scalar_subquery())
    query = (select(Lesson.start_at, Lesson.end_at, Lesson.topic, Lesson.status,
                    tutor.first_name, tutor.last_name, student.first_name, student.last_name)
             .join(tutor, tutor.user_id == Lesson.tutor_id).outerjoin(student, student.user_id == participant)
             .where(*filters).order_by(Lesson.start_at.desc(), Lesson.id.desc()))
    return (await db.execute(query)).all()


async def for_connections(db, user, peer_ids, current):
    from sqlalchemy import func

    if not peer_ids:
        return {}, {}
    if user.role == "tutor":
        peer = LessonParticipant.user_id
        extra = (Lesson.tutor_id == user.id, peer.in_(peer_ids))
        def scope(query):
            return query.join(LessonParticipant, LessonParticipant.lesson_id == Lesson.id).where(*extra)
    else:
        peer = Lesson.tutor_id
        def scope(query):
            return query.where(belongs_to(user.id), peer.in_(peer_ids))
    upcoming = scope(select(peer, Lesson)).where(
        Lesson.status.in_(ACTIVE), Lesson.end_at > current,
    ).distinct(peer).order_by(peer, Lesson.start_at, Lesson.id)
    completed = scope(select(peer, func.count(Lesson.id)).select_from(Lesson)).where(
        Lesson.status == "completed",
    ).group_by(peer)
    return dict((await db.execute(upcoming)).tuples().all()), dict((await db.execute(completed)).tuples().all())
