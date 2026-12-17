from fastapi import APIRouter

from app.core.deps import CurrentUser, DB
from app.services.board import completed_snapshot

router = APIRouter(tags=["Доска"])


@router.get("/lessons/{lesson_id}/board")
async def snapshot(lesson_id: int, user: CurrentUser, db: DB):
    return await completed_snapshot(db, user, lesson_id)
