from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from app.models import LoginSession, TutorStudent, User


async def by_email(db, email, lock=False):
    query = select(User).where(User.email == email)
    return await db.scalar(query.with_for_update() if lock else query)


async def by_code(db, code):
    return await db.scalar(select(User).where(User.code == code))


async def login_session(db, session_id, lock=False):
    query = select(LoginSession).where(LoginSession.id == session_id)
    return await db.scalar(query.with_for_update() if lock else query)


async def revoke_sessions(db, user_id):
    await db.execute(delete(LoginSession).where(LoginSession.user_id == user_id))


async def link(db, tutor_id, student_id):
    return await db.scalar(select(TutorStudent).where(
        TutorStudent.tutor_id == tutor_id, TutorStudent.student_id == student_id,
    ))


async def ensure_link(db, tutor_id, student_id):
    query = insert(TutorStudent).values(tutor_id=tutor_id, student_id=student_id)
    new_id = await db.scalar(query.on_conflict_do_nothing(
        constraint="one_connection_per_pair",
    ).returning(TutorStudent.id))
    return await link(db, tutor_id, student_id), new_id is not None


async def connections(db, user, relation_id=None, status=None):
    from sqlalchemy import and_
    from app.models import StudentBalance

    owns = TutorStudent.tutor_id if user.role == "tutor" else TutorStudent.student_id
    peer = TutorStudent.student_id if user.role == "tutor" else TutorStudent.tutor_id
    query = (select(TutorStudent, User, StudentBalance.balance).join(User, peer == User.id)
             .outerjoin(StudentBalance, and_(StudentBalance.tutor_id == TutorStudent.tutor_id,
                                             StudentBalance.student_id == TutorStudent.student_id))
             .where(owns == user.id).order_by(TutorStudent.id))
    if relation_id is not None:
        query = query.where(TutorStudent.id == relation_id)
    if status:
        query = query.where(TutorStudent.status == status)
    return (await db.execute(query)).all()


async def notes(db, relation_id, author_id):
    from app.models import StudentNote

    query = select(StudentNote).where(StudentNote.connection_id == relation_id, StudentNote.author_id == author_id)
    return list(await db.scalars(query.order_by(StudentNote.created_at.desc(), StudentNote.id.desc())))
