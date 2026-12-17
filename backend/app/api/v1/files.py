from fastapi import APIRouter, File, Query, Response, UploadFile
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from app.core.deps import CurrentUser, DB
from app.core.errors import fail
from app.media.storage import path_for
from app.services import file as files

router = APIRouter(tags=["Файлы"])
private = {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}


@router.post("/lessons/{lesson_id}/files", status_code=201)
async def upload(lesson_id: int, user: CurrentUser, db: DB, file: UploadFile = File()):
    return await files.upload_for_lesson(db, user, lesson_id, file)


@router.get("/files/{file_id}")
async def download(file_id: int, user: CurrentUser, db: DB, page: int | None = Query(None, ge=1)):
    file = await files.readable(db, user, file_id)
    if file.shared_page and file.owner_id != user.id and page != file.shared_page:
        fail(404, "Страница не найдена")
    if page is not None:
        if not file.pages or page > file.pages:
            fail(422, "Страница не найдена")
        data = await run_in_threadpool(files.render_page, file.key, page)
        return Response(data, media_type="image/png", headers=private)
    return FileResponse(path_for(file.key), media_type=file.mime, filename=file.name,
                        content_disposition_type="attachment", headers=private)
