from fastapi import APIRouter, Query

from app.core.deps import CurrentUser, DB
from app.schemas.chat import DirectCreate
from app.services import chat

router = APIRouter(prefix="/chat", tags=["Личная переписка"])


@router.get("/dialogs")
async def dialogs(user: CurrentUser, db: DB):
    return await chat.dialogs(db, user)


@router.get("/dialogs/{user_id}")
async def messages(user_id: int, user: CurrentUser, db: DB, before: int | None = Query(None, ge=1)):
    return await chat.messages(db, user, user_id, before)


@router.post("/dialogs/{user_id}", status_code=201)
async def send(user_id: int, data: DirectCreate, user: CurrentUser, db: DB):
    return await chat.send(db, user, user_id, data)


@router.post("/dialogs/{user_id}/read")
async def read(user_id: int, user: CurrentUser, db: DB):
    return await chat.read(db, user, user_id)
