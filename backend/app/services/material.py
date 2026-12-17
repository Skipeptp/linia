from urllib.parse import urlparse

from app.core.deps import require_role
from app.core.errors import fail
from app.media import storage
from app.models import BoardFile, Material
from app.repositories.material import list_owned
from app.services import file as files


def describe(material):
    return {"id": material.id, "kind": material.kind, "title": material.title,
            "text": material.text, "tags": material.tags,
            "file": files.describe(material.file) if material.file else None}


async def owned(db, user, material_id):
    require_role(user, "tutor")
    material = await db.get(Material, material_id)
    if not material or material.owner_id != user.id:
        fail(404, "Материал не найден")
    return material


async def list_materials(db, user, query, tag):
    require_role(user, "tutor")
    return {"items": [describe(item) for item in await list_owned(db, user.id, query, tag)]}


async def create(db, user, kind, title, text, tags, upload):
    require_role(user, "tutor")
    title, text = title.strip(), text.strip()
    tags = list(dict.fromkeys(tag.strip() for tag in tags.split(",") if tag.strip()))
    if not title or len(tags) > 20 or any(len(tag) > 40 for tag in tags):
        fail(422, "Введите название и до 20 коротких тегов")
    if kind in {"file", "image"} and upload is None:
        fail(422, "Выберите файл")
    if kind == "note" and not text:
        fail(422, "Введите текст заметки")
    if kind == "link":
        link = urlparse(text)
        if link.scheme not in {"https", "http"} or not link.hostname:
            fail(422, "Введите ссылку HTTP или HTTPS")
    file = await files.store(db, user, upload, images_only=kind == "image") if kind in {"file", "image"} else None
    material = Material(owner_id=user.id, kind=kind, title=title, text=text, tags=tags, file=file)
    db.add(material)
    try:
        await db.commit()
    except Exception:
        if file:
            storage.delete(file.key)
        raise
    return describe(material)


async def remove(db, user, material_id):
    material = await owned(db, user, material_id)
    # Объект файла может использовать уже сохранённая доска.
    await db.delete(material)
    await db.commit()


async def insert_in_room(db, user, lesson_id, material_id, page):
    require_role(user, "tutor")
    await files.room_lesson(db, user, lesson_id, lock=True)
    material = await owned(db, user, material_id)
    if not material.file:
        return {"file_id": None, "kind": "text", "text": material.text}
    source = material.file
    if source.pages and not 1 <= (page or 0) <= source.pages:
        fail(422, "Выберите страницу PDF")
    shared = BoardFile(owner_id=user.id, lesson_id=lesson_id, key=source.key, name=source.name,
                       mime=source.mime, pages=source.pages, shared_page=page if source.pages else None)
    db.add(shared)
    await db.commit()
    return {"file_id": shared.id, "kind": "image", "text": None}
