from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DB
from app.services import notification

router = APIRouter(prefix="/notifications", tags=["Уведомления"])


@router.get("")
async def inbox(user: CurrentUser, db: DB, before: int | None = Query(None, ge=1)):
    return await notification.inbox(db, user, before)


@router.post("/read-all")
async def read_all(user: CurrentUser, db: DB):
    return await notification.read_all(db, user)
