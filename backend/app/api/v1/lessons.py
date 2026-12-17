from typing import Literal

from fastapi import APIRouter, Query, Response
from pydantic import AwareDatetime

from app.core.deps import CurrentUser, DB
from app.services import lesson as service

router = APIRouter(prefix="/lessons", tags=["Занятия"])


HistoryStatus = Literal["completed", "cancelled"]


@router.get("/history")
async def history(user: CurrentUser, db: DB, start: AwareDatetime | None = None,
                  end: AwareDatetime | None = None, status: HistoryStatus | None = None,
                  offset: int = Query(0, ge=0)):
    return await service.history(db, user, start, end, status, offset)


@router.get("/history.csv")
async def history_csv(user: CurrentUser, db: DB, start: AwareDatetime | None = None,
                      end: AwareDatetime | None = None, status: HistoryStatus | None = None):
    content = await service.history_csv(db, user, start, end, status)
    return Response(content, media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="linia-history.csv"'})


@router.get("/{lesson_id}")
async def read(lesson_id: int, user: CurrentUser, db: DB):
    return service.present(await service.own_lesson(db, user, lesson_id))


@router.post("/{lesson_id}/cancel")
async def cancel(lesson_id: int, user: CurrentUser, db: DB):
    return await service.cancel(db, user, lesson_id)


@router.post("/{lesson_id}/complete")
async def complete(lesson_id: int, user: CurrentUser, db: DB):
    return await service.complete(db, user, lesson_id)
