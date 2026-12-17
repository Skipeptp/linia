from typing import Literal

from fastapi import APIRouter, File, Form, Query, Response, UploadFile
from pydantic import Field

from app.core.deps import CurrentUser, DB
from app.schemas.user import Input
from app.services import material as service

router = APIRouter(tags=["Библиотека"])


class PageSelection(Input):
    page: int | None = Field(default=None, ge=1)


@router.get("/materials")
async def materials(user: CurrentUser, db: DB, q: str = Query("", max_length=160), tag: str = Query("", max_length=40)):
    return await service.list_materials(db, user, q, tag)


@router.post("/materials", status_code=201)
async def create(user: CurrentUser, db: DB, kind: Literal["file", "image", "link", "note"] = Form(),
                 title: str = Form(max_length=160), text: str = Form("", max_length=2000),
                 tags: str = Form("", max_length=1000), file: UploadFile | None = File(None)):
    return await service.create(db, user, kind, title, text, tags, file)


@router.delete("/materials/{material_id}", status_code=204)
async def remove(material_id: int, user: CurrentUser, db: DB):
    await service.remove(db, user, material_id)
    return Response(status_code=204)


@router.post("/lessons/{lesson_id}/materials/{material_id}", status_code=201)
async def insert(lesson_id: int, material_id: int, selection: PageSelection, user: CurrentUser, db: DB):
    return await service.insert_in_room(db, user, lesson_id, material_id, selection.page)
