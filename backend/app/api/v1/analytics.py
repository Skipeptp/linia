from typing import Literal

from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DB
from app.services import analytics

router = APIRouter(prefix="/analytics", tags=["Аналитика"])


@router.get("")
async def activity(user: CurrentUser, db: DB, group: Literal["week", "month"] = "week", count: int = Query(8, ge=1, le=24)):
    return await analytics.activity(db, user, group, count)
