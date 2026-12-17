from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select

from app.core.security import now
from app.models import Lesson
from app.repositories.lesson import belongs_to


def period_starts(today, group, count):
    if group == "week":
        first = today - timedelta(days=today.weekday())
        return [first - timedelta(weeks=i) for i in reversed(range(count + 1))]
    starts = [today.replace(day=1)]
    for _ in range(count):
        starts.append((starts[-1] - timedelta(days=1)).replace(day=1))
    return list(reversed(starts))


async def activity(db, user, group, count):
    name = user.profile.timezone
    zone = ZoneInfo(name)
    current = now().astimezone(zone).date()
    # Нужны count периодов вместе с текущим. Верхняя граница — начало следующего.
    starts = period_starts(current, group, count - 1)
    if group == "week":
        following = starts[-1] + timedelta(days=7)
    else:
        following = (starts[-1] + timedelta(days=32)).replace(day=1)
    first, end = [datetime.combine(value, time.min, tzinfo=zone) for value in (starts[0], following)]

    completed = Lesson.status == "completed"
    period = func.date_trunc(group, func.timezone(name, Lesson.start_at)).label("period")
    seconds = func.extract("epoch", Lesson.end_at - Lesson.start_at)
    scope = belongs_to(user.id)
    by_lesson = (select(period, func.count().filter(completed), func.count().filter(Lesson.status == "cancelled"),
                       func.coalesce(func.sum(seconds).filter(completed), 0))
                 .where(scope, Lesson.start_at >= first, Lesson.start_at < end).group_by("period"))
    by_booking = (select(func.date_trunc(group, func.timezone(name, Lesson.booked_at)).label("period"), func.count())
                  .where(scope, Lesson.booked_at >= first, Lesson.booked_at < end).group_by("period"))

    totals = {date.date(): (lesson_count, cancelled, duration) for date, lesson_count, cancelled, duration
              in (await db.execute(by_lesson)).all()}
    bookings = {date.date(): value for date, value in (await db.execute(by_booking)).all()}
    items = []
    for day in starts:
        lesson_count, cancelled, duration = totals.get(day, (0, 0, 0))
        items.append({"period": day, "lessons": lesson_count, "bookings": bookings.get(day, 0),
                      "cancelled": cancelled, "hours": round(float(duration) / 3600, 2)})
    return {"items": items}
