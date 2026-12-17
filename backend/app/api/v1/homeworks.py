from fastapi import APIRouter, File, Form, UploadFile
from pydantic import AwareDatetime

from app.core.deps import CurrentUser, DB
from app.schemas.homework import Review
from app.services import homework as service

router = APIRouter(prefix="/homeworks", tags=["Домашние задания"])


@router.get("")
async def list_homeworks(user: CurrentUser, db: DB):
    return await service.list_homeworks(db, user)


@router.post("", status_code=201)
async def create(user: CurrentUser, db: DB, student_id: int = Form(), title: str = Form(max_length=160),
                 text: str = Form(max_length=6000), due_at: AwareDatetime = Form(),
                 files: list[UploadFile] = File(default_factory=list)):
    return await service.create(db, user, student_id, title, text, due_at, files)


@router.post("/{homework_id}/submission")
async def submit(homework_id: int, user: CurrentUser, db: DB, text: str = Form("", max_length=6000),
                 files: list[UploadFile] = File(default_factory=list)):
    return await service.submit(db, user, homework_id, text, files)


@router.post("/{homework_id}/review")
async def review(homework_id: int, data: Review, user: CurrentUser, db: DB):
    return await service.review(db, user, homework_id, data)
