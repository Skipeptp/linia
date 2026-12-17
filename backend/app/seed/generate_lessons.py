import argparse
import asyncio
from datetime import timedelta

from sqlalchemy import func, insert, select
from sqlalchemy.engine import make_url

from app.config import settings
from app.core.security import hash_password, now
from app.database import Session, engine
from app.models import Lesson, LessonParticipant, Slot, User
from app.repositories.user import ensure_link
from app.seed.seed import NAMES, PASSWORD, account

TUTOR_EMAIL = "load-tutor.linia@example.com"
TOPIC = "Нагрузочный набор"


def require_test_database():
    url = make_url(settings.db_url)
    if not url.database or not url.database.endswith("_test"):
        raise SystemExit("Для генератора используйте отдельную БД с суффиксом _test")


async def generate(count):
    require_test_database()
    password_hash = await hash_password(PASSWORD)
    async with Session() as db:
        tutor = await account(db, TUTOR_EMAIL, password_hash, "tutor", "Тестовый", "Репетитор")
        await db.get(User, tutor.id, with_for_update=True)
        students = [await account(db, f"load-{login}.linia@example.com", password_hash, "student", first, last, grade)
                    for login, first, last, grade in NAMES]
        for student in students:
            await ensure_link(db, tutor.id, student.id)
        condition = (Lesson.tutor_id == tutor.id, Lesson.topic == TOPIC)
        existing = await db.scalar(select(func.count(Lesson.id)).where(*condition))
        first = await db.scalar(select(func.min(Lesson.start_at)).where(*condition))
        end = first or now().replace(hour=0, minute=0, second=0, microsecond=0)
        for offset in range(0, max(0, count - existing), 500):
            size = min(500, count - existing - offset)
            dates = [end - timedelta(hours=index + 1) for index in range(offset, offset + size)]
            slot_rows = [{"tutor_id": tutor.id, "start_at": date, "end_at": date + timedelta(minutes=45),
                          "topic": TOPIC} for date in dates]
            slots = (await db.execute(insert(Slot).returning(Slot.id, Slot.start_at), slot_rows)).all()
            lesson_rows = [{"slot_id": slot_id, "tutor_id": tutor.id, "start_at": start,
                            "end_at": start + timedelta(minutes=45), "booked_at": start - timedelta(days=2),
                            "status": "cancelled" if (offset + index) % 8 == 0 else "completed", "topic": TOPIC}
                           for index, (slot_id, start) in enumerate(slots)]
            lesson_ids = list(await db.scalars(insert(Lesson).returning(Lesson.id), lesson_rows))
            await db.execute(insert(LessonParticipant), [
                {"lesson_id": lesson_id, "user_id": students[index % len(students)].id}
                for index, lesson_id in enumerate(lesson_ids)
            ])
        await db.commit()
    print(f"Занятий у {TUTOR_EMAIL}: {max(existing, count)}")


async def main(count):
    try:
        await generate(count)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Сформировать набор занятий в тестовой БД")
    parser.add_argument("--count", type=int, default=10_000, choices=range(1, 100_001), metavar="1..100000")
    asyncio.run(main(parser.parse_args().count))
