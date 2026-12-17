from fastapi import APIRouter, Response
from pydantic import AwareDatetime

from app.core.deps import CurrentUser, DB
from app.schemas.slot import SlotCreate, SlotUpdate
from app.services import schedule

router = APIRouter(prefix="/slots", tags=["Расписание"])


@router.get("")
async def calendar(start: AwareDatetime, end: AwareDatetime, user: CurrentUser, db: DB):
    return await schedule.calendar(db, user, start, end)


@router.post("", status_code=201)
async def create(data: SlotCreate, user: CurrentUser, db: DB):
    return await schedule.create(db, user, data)


@router.patch("/{slot_id}")
async def update(slot_id: int, data: SlotUpdate, user: CurrentUser, db: DB):
    return await schedule.update(db, user, slot_id, data)


@router.delete("/{slot_id}", status_code=204)
async def remove(slot_id: int, user: CurrentUser, db: DB):
    await schedule.remove(db, user, slot_id)
    return Response(status_code=204)


@router.post("/{slot_id}/book", status_code=201)
async def book(slot_id: int, user: CurrentUser, db: DB):
    return await schedule.book(db, user, slot_id)
