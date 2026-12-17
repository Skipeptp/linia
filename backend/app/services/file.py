from io import BytesIO
from pathlib import Path
from threading import Lock

import pypdfium2 as pdfium
from PIL import Image, ImageOps, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from app.config import IMAGE_FORMATS, MAX_PDF_PAGES, settings
from app.core.errors import fail
from app.core.security import now
from app.media import storage
from app.models import BoardFile
from app.repositories.board import references_file
from app.repositories.homework import may_download
from app.services.lesson import can_enter, own_lesson

pdf_lock = Lock()
IMAGE_TYPES = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}


def describe(file):
    return {"id": file.id, "name": file.name, "mime": file.mime, "pages": file.pages,
            "url": f"/api/v1/files/{file.id}"}


def read_image(data):
    with Image.open(BytesIO(data), formats=list(IMAGE_FORMATS)) as raw:
        if raw.width * raw.height > 16_000_000:
            fail(413, "Изображение слишком большое")
        image = ImageOps.exif_transpose(raw)
        output = BytesIO()
        if raw.format == "JPEG":
            image = image.convert("RGB")
        image.save(output, format=raw.format)
        return output.getvalue(), IMAGE_TYPES[raw.format], None


def inspect(data):
    if data.startswith(b"%PDF-"):
        try:
            with pdf_lock, pdfium.PdfDocument(data) as document:
                pages = len(document)
                if not 1 <= pages <= MAX_PDF_PAGES:
                    fail(413, f"PDF должен содержать от 1 до {MAX_PDF_PAGES} страниц")
            return data, "application/pdf", pages
        except pdfium.PdfiumError:
            fail(415, "Не удалось открыть PDF. Проверьте файл и защиту паролем")
    try:
        return read_image(data)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        fail(415, "Поддерживаются PNG, JPEG, WebP и PDF")


async def store(db, user, upload, lesson_id=None, images_only=False):
    limit = settings.max_file_mb * 1024**2
    data = await upload.read(limit + 1)
    if len(data) > limit:
        fail(413, "Файл слишком большой")
    data, mime, pages = await run_in_threadpool(inspect, data)
    if images_only and pages:
        fail(415, "Выберите изображение PNG, JPEG или WebP")
    filename = Path((upload.filename or "Файл").replace("\\", "/")).name[:200] or "Файл"
    extension = "." + mime.split("/")[1]
    key = await run_in_threadpool(storage.save_bytes, data, extension)
    record = BoardFile(owner_id=user.id, lesson_id=lesson_id, key=key, name=filename, mime=mime, pages=pages)
    db.add(record)
    try:
        await db.flush()
    except Exception:
        storage.delete(key)
        raise
    return record


async def room_lesson(db, user, lesson_id, lock=False):
    lesson = await own_lesson(db, user, lesson_id, lock=lock)
    if not can_enter(lesson, now()):
        fail(409, "Комната закрыта")
    return lesson


async def upload_for_lesson(db, user, lesson_id, upload):
    await room_lesson(db, user, lesson_id, lock=True)
    record = await store(db, user, upload, lesson_id)
    try:
        await db.commit()
    except Exception:
        storage.delete(record.key)
        raise
    return describe(record)


async def readable(db, user, file_id):
    file = await db.get(BoardFile, file_id)
    if not file:
        fail(404, "Файл не найден")
    if file.owner_id == user.id:
        return file
    if file.lesson_id:
        await own_lesson(db, user, file.lesson_id)
        if await references_file(db, file.lesson_id, file.id):
            return file
    elif await may_download(db, user.id, file.id):
        return file
    fail(404, "Файл не найден")


def render_page(key, page):
    try:
        with pdf_lock, pdfium.PdfDocument(storage.path_for(key)) as document:
            selected = document[page - 1]
            try:
                width, height = selected.get_size()
                scale = min(2, 1600 / max(width, height))
                bitmap = selected.render(scale=scale)
                try:
                    output = BytesIO()
                    bitmap.to_pil().save(output, "PNG")
                    return output.getvalue()
                finally:
                    bitmap.close()
            finally:
                selected.close()
    except (pdfium.PdfiumError, OSError, ValueError, ZeroDivisionError):
        fail(415, "Не удалось прочитать страницу PDF")
