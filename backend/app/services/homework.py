from app.config import settings
from app.core.deps import require_role
from app.core.errors import fail
from app.core.security import now
from app.media import storage
from app.models import Homework, HomeworkSubmission, User
from app.realtime import events
from app.repositories import homework as homeworks
from app.repositories.user import link
from app.services import file as files
from app.services.user import display_name


def describe(homework, student):
    answer = homework.submission
    submission = None if answer is None else {
        "text": answer.text, "files": [files.describe(item) for item in answer.files],
        "submitted_at": answer.submitted_at, "passed": answer.passed,
        "grade": answer.grade, "comment": answer.comment,
    }
    return {"id": homework.id, "tutor_id": homework.tutor_id, "student_id": homework.student_id,
            "student_name": display_name(student), "title": homework.title, "text": homework.text,
            "due_at": homework.due_at, "files": [files.describe(item) for item in homework.files],
            "submission": submission}


async def list_homeworks(db, user):
    return {"items": [describe(homework, student) for homework, student in await homeworks.list_owned(db, user)]}


async def attachments(db, user, uploads, stored):
    if len(uploads) > 5 or sum(file.size or 0 for file in uploads) > settings.max_file_mb * 1024**2:
        fail(413, "Слишком много вложений или превышен их общий размер")
    for upload in uploads:
        if upload.filename:
            stored.append(await files.store(db, user, upload))


async def create(db, user, student_id, title, text, due_at, uploads):
    require_role(user, "tutor")
    if not await link(db, user.id, student_id):
        fail(404, "Ученик не найден")
    student = await db.get(User, student_id)
    title, text = title.strip(), text.strip()
    if not title or not text:
        fail(422, "Введите название и текст задания")
    if due_at <= now():
        fail(422, "Укажите срок в будущем")
    added = []
    try:
        await attachments(db, user, uploads, added)
        homework = Homework(tutor_id=user.id, student_id=student_id, title=title, text=text,
                            due_at=due_at, files=added, submission=None)
        db.add(homework)
        items = events.record(db, "homework_new", [student_id], title, "/homeworks")
        await db.commit()
    except Exception:
        for record in added:
            storage.delete(record.key)
        raise
    await events.publish_notifications(items)
    return describe(homework, student)


async def find(db, user, homework_id):
    homework = await homeworks.owned(db, user, homework_id, lock=True)
    if homework is None:
        fail(404, "Задание не найдено")
    return homework


async def submit(db, user, homework_id, text, uploads):
    require_role(user, "student")
    homework = await find(db, user, homework_id)
    answer = homework.submission
    if answer and answer.passed is not None:
        fail(409, "Ответ уже проверен")
    text = text.strip()
    if not text and not any(file.filename for file in uploads):
        fail(422, "Введите ответ или приложите файл")
    added, obsolete = [], []
    try:
        await attachments(db, user, uploads, added)
        if answer:
            obsolete = list(answer.files)
            answer.text, answer.submitted_at, answer.files = text, now(), added
            await db.flush()
            for item in obsolete:
                await db.delete(item)
        else:
            homework.submission = HomeworkSubmission(text=text, submitted_at=now(), files=added)
        await db.commit()
    except Exception:
        for record in added:
            storage.delete(record.key)
        raise
    for record in obsolete:
        storage.delete(record.key)
    return describe(homework, user)


async def review(db, user, homework_id, data):
    require_role(user, "tutor")
    homework = await find(db, user, homework_id)
    if not homework.submission:
        fail(409, "Ученик ещё не отправил ответ")
    answer = homework.submission
    first_review = answer.passed is None
    answer.passed, answer.grade, answer.comment = data.passed, data.grade, data.comment.strip()
    student = await db.get(User, homework.student_id)
    items = events.record(db, "homework_reviewed", [student.id], homework.title, "/homeworks") if first_review else []
    await db.commit()
    await events.publish_notifications(items)
    return describe(homework, student)
