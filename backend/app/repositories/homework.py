from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import Homework, User
from app.models.homework import homework_files, submission_files


async def owned(db, user, homework_id, lock=False):
    key = Homework.tutor_id if user.role == "tutor" else Homework.student_id
    query = select(Homework).where(Homework.id == homework_id, key == user.id)
    return await db.scalar(query.with_for_update() if lock else query)


async def list_owned(db, user):
    key = Homework.tutor_id if user.role == "tutor" else Homework.student_id
    query = (select(Homework, User).join(User, User.id == Homework.student_id)
             .options(selectinload(User.profile)).where(key == user.id).order_by(Homework.due_at.desc()))
    return (await db.execute(query)).all()


async def may_download(db, user_id, file_id):
    for table in (homework_files, submission_files):
        query = select(Homework.id).join(table, table.c.homework_id == Homework.id).where(
            table.c.file_id == file_id, (Homework.tutor_id == user_id) | (Homework.student_id == user_id),
        ).limit(1)
        if await db.scalar(query) is not None:
            return True
    return False
