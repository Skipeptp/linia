import asyncio
from datetime import datetime, time, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw
from sqlalchemy import select

from app.config import settings
from app.core.security import hash_password, now
from app.database import Session, engine
from app.media.storage import save_bytes
from app.models import (BoardFile, DirectMessage, Homework, Lesson, LessonParticipant, Material, Profile,
                        Slot, StudentBalance, Subscription, User)
from app.repositories.user import by_email, ensure_link
from app.services.auth import generate_code

TUTOR_EMAIL = "tutor.linia@example.com"
STUDENT_EMAIL = "anya.linia@example.com"
PASSWORD = "Linia-demo-2026"
LIVE_TOPIC = "Демонстрационное занятие"
NAMES = [
    ("anya", "Аня", "Соколова", 9),
    ("danila", "Данила", "Морозов", 10),
    ("rodion", "Родион", "Белов", 8),
    ("kseniya", "Ксения", "Лебедева", 9),
    ("nikita", "Никита", "Волков", 11),
    ("timofey", "Тимофей", "Орлов", 7),
]


async def account(db, email, password_hash, role, first, last, grade=None):
    existing = await by_email(db, email)
    if existing is not None:
        if existing.role != role:
            raise RuntimeError(f"Демонстрационный адрес занят другой ролью: {email}")
        return existing
    user = User(email=email, password_hash=password_hash, role=role, code=generate_code(),
                profile=Profile(first_name=first, last_name=last, grade=grade,
                                timezone=settings.default_timezone,
                                subjects=["Математика", "Информатика"] if role == "tutor" else [],
                                bio="Занятия по школьной математике и подготовка к ОГЭ." if role == "tutor" else ""))
    db.add(user)
    await db.flush()
    return user


async def overlapping(db, user, start, end):
    return list(await db.scalars(select(Slot).where(Slot.tutor_id == user.id, Slot.deleted_at.is_(None),
                                                   Slot.start_at < end, Slot.end_at > start)))


async def slot_if_free(db, tutor, start, end, topic, student=None, status="planned"):
    if await overlapping(db, tutor, start, end):
        return None
    slot = Slot(tutor_id=tutor.id, start_at=start, end_at=end, topic=topic)
    db.add(slot)
    await db.flush()
    if student:
        db.add(Lesson(slot_id=slot.id, tutor_id=tutor.id, start_at=start, end_at=end, status=status,
                      topic=topic, booked_at=start - timedelta(days=1),
                      completed_at=end if status == "completed" else None,
                      participants=[LessonParticipant(user_id=student.id)]))
    return slot


async def live_lesson(db, tutor, student, current):
    lesson = await db.scalar(select(Lesson).where(
        Lesson.tutor_id == tutor.id, Lesson.topic == LIVE_TOPIC, Lesson.status.in_(("planned", "in_progress")),
        Lesson.start_at <= current, Lesson.end_at >= current + timedelta(minutes=10),
    ).order_by(Lesson.id.desc()).limit(1))
    if lesson:
        return lesson.id
    start, end = current - timedelta(minutes=1), current + timedelta(minutes=45)
    for conflict in await overlapping(db, tutor, start, end):
        if conflict.topic != LIVE_TOPIC:
            raise RuntimeError("Время демонстрационного урока занято обычным слотом демо-репетитора")
        conflict.deleted_at = current
        existing = await db.scalar(select(Lesson).where(Lesson.slot_id == conflict.id,
                                                       Lesson.status.in_(("planned", "in_progress"))))
        if existing:
            existing.status = "cancelled"
    await db.flush()
    slot = await slot_if_free(db, tutor, start, end, LIVE_TOPIC, student, "in_progress")
    await db.flush()
    return await db.scalar(select(Lesson.id).where(Lesson.slot_id == slot.id))


def exercise_pdf():
    pages = []
    for formula in ("2x + 3 = 11", "3x - 5 = 10"):
        page = Image.new("RGB", (880, 660), "white")
        draw = ImageDraw.Draw(page)
        draw.rounded_rectangle((36, 44, 844, 614), radius=16, outline="#38664c", width=4)
        draw.text((78, 82), formula, fill="#25312d", font_size=54)
        for y in range(220, 560, 66):
            draw.line((86, y, 794, y), fill="#bccdc0", width=2)
        pages.append(page)
    data = BytesIO()
    pages[0].save(data, "PDF", save_all=True, append_images=pages[1:])
    return data.getvalue()


async def content(db, tutor, students, current):
    if not await db.scalar(select(Subscription.id).where(Subscription.tutor_id == tutor.id).limit(1)):
        db.add_all([Subscription(tutor_id=tutor.id, title="Четыре урока", lessons=4, price=4800),
                    Subscription(tutor_id=tutor.id, title="Восемь уроков", lessons=8, price=8800)])
    if not await db.scalar(select(Material.id).where(Material.owner_id == tutor.id, Material.title == "Линейные уравнения").limit(1)):
        material_file = BoardFile(owner_id=tutor.id, name="Уравнения.pdf", mime="application/pdf", pages=2,
                                  key=save_bytes(exercise_pdf(), ".pdf"))
        db.add(Material(owner_id=tutor.id, kind="file", title="Линейные уравнения",
                        tags=["Алгебра", "ОГЭ"], file=material_file))
        db.add(Material(owner_id=tutor.id, kind="note", title="Проверка решения",
                        text="Подставьте найденное значение в исходное уравнение.", tags=["Алгебра"]))
    for student, title in zip(students, ["Решить уравнения", "Упростить выражения", "Дроби и проценты"]):
        if not await db.scalar(select(Homework.id).where(Homework.tutor_id == tutor.id, Homework.student_id == student.id).limit(1)):
            db.add(Homework(tutor_id=tutor.id, student_id=student.id, title=title,
                            text="Решите три примера из урока и приложите фото решения.", due_at=current + timedelta(days=3)))
    if not await db.scalar(select(DirectMessage.id).where(DirectMessage.sender_id == students[0].id,
                                                         DirectMessage.recipient_id == tutor.id).limit(1)):
        db.add(DirectMessage(sender_id=students[0].id, recipient_id=tutor.id,
                             text="Здравствуйте! Я подготовила вопросы к уроку.", created_at=current))


async def seed():
    current = now().astimezone(ZoneInfo(settings.default_timezone))
    password_hash = await hash_password(PASSWORD)
    async with Session() as db:
        tutor = await account(db, TUTOR_EMAIL, password_hash, "tutor", "Елена", "Петрова")
        await db.get(User, tutor.id, with_for_update=True)
        students = [await account(db, f"{login}.linia@example.com", password_hash, "student", first, last, grade)
                    for login, first, last, grade in NAMES]
        for index, student in enumerate(students):
            relation, created = await ensure_link(db, tutor.id, student.id)
            if created:
                relation.subject = "Математика"
            balance = await db.get(StudentBalance, (tutor.id, student.id))
            if balance is None:
                db.add(StudentBalance(tutor_id=tutor.id, student_id=student.id, balance=3 if index == 0 else index))
            elif index == 0 and balance.balance == 0:
                balance.balance = 3

        lesson_id = await live_lesson(db, tutor, students[0], current)
        week = current.date() - timedelta(days=current.weekday())
        zone = current.tzinfo
        for index, student in enumerate(students):
            day = week + timedelta(days=index)
            for hour, topic in [(16, "Алгебра"), (18, "Подготовка к ОГЭ")]:
                start = datetime.combine(day, time(hour), zone)
                end = start + timedelta(minutes=50)
                if start > current + timedelta(minutes=50):
                    await slot_if_free(db, tutor, start, end, topic, student if hour == 16 else None)
                elif end < current - timedelta(hours=2) and hour == 16:
                    await slot_if_free(db, tutor, start, end, topic, student, "completed")
        for index, student in enumerate(students):
            day = current.date() - timedelta(days=index + 2)
            start = datetime.combine(day, time(13), zone)
            await slot_if_free(db, tutor, start, start + timedelta(hours=1),
                               "Разбор задач", student, "cancelled" if index == 4 else "completed")
        free = await db.scalar(select(Slot.id).where(
            Slot.tutor_id == tutor.id, Slot.deleted_at.is_(None), Slot.start_at > current,
            ~select(Lesson.id).where(Lesson.slot_id == Slot.id, Lesson.status != "cancelled").exists(),
        ).order_by(Slot.start_at).limit(1))
        if free is None:
            start = (current + timedelta(hours=2)).replace(minute=0, second=0, microsecond=0)
            for _ in range(24):
                slot = await slot_if_free(db, tutor, start, start + timedelta(hours=1), "Свободный слот")
                if slot:
                    free = slot.id
                    break
                start += timedelta(hours=1)
        if free is None:
            raise RuntimeError("Для демо не удалось найти свободное время")
        await content(db, tutor, students, current)
        await db.commit()
    print(f"Демонстрационное занятие /lessons/{lesson_id}, свободный слот {free}")


async def main():
    try:
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
