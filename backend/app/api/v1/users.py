from typing import Literal

from fastapi import APIRouter, File, Query, UploadFile
from fastapi.responses import FileResponse

from app.core.deps import CurrentUser, DB
from app.core.errors import fail
from app.media.storage import path_for
from app.models import Profile
from app.repositories.user import link
from app.schemas.tutor_student import ConnectionUpdate, NoteCreate
from app.services import connections as relations
from app.schemas.user import LinkCode, ProfileUpdate
from app.services import user as service

router = APIRouter(prefix="/users", tags=["Пользователи"])


@router.get("/me")
async def me(user: CurrentUser):
    return service.profile(user)


@router.patch("/me")
async def edit_profile(data: ProfileUpdate, user: CurrentUser, db: DB):
    return await service.update_profile(db, user, data)


@router.post("/me/avatar")
async def set_avatar(user: CurrentUser, db: DB, file: UploadFile = File()):
    return await service.set_avatar(db, user, file)


@router.get("/{user_id}/avatar")
async def avatar(user_id: int, user: CurrentUser, db: DB):
    if user.id != user_id:
        tutor_id, student_id = (user.id, user_id) if user.role == "tutor" else (user_id, user.id)
        if not await link(db, tutor_id, student_id):
            fail(404, "Аватар не найден")
    profile = await db.get(Profile, user_id)
    if not profile or not profile.avatar:
        fail(404, "Аватар не найден")
    return FileResponse(path_for(profile.avatar), media_type="image/png",
                        headers={"Cache-Control": "private, no-store"})


@router.post("/link")
async def connect(data: LinkCode, user: CurrentUser, db: DB):
    return await service.connect(db, user, data.code)


@router.get("/connections")
async def connections(user: CurrentUser, db: DB, q: str = Query("", max_length=160),
                      subject: str = Query("", max_length=80), status: Literal["active", "paused"] | None = None):
    return await relations.list_connections(db, user, q, subject, status)


@router.get("/connections/{relation_id}")
async def connection(relation_id: int, user: CurrentUser, db: DB):
    return await relations.detail(db, user, relation_id)


@router.patch("/connections/{relation_id}")
async def edit_connection(relation_id: int, data: ConnectionUpdate, user: CurrentUser, db: DB):
    return await relations.edit(db, user, relation_id, data)


@router.post("/connections/{relation_id}/notes", status_code=201)
async def add_note(relation_id: int, data: NoteCreate, user: CurrentUser, db: DB):
    return await relations.add_note(db, user, relation_id, data)
