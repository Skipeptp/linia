from uuid import UUID

from fastapi.encoders import jsonable_encoder

from app.core.errors import fail
from app.core.security import now
from app.models import Board, BoardElement, BoardFile, BoardOperation, ChatMessage
from app.repositories import board as boards, chat
from app.services import lesson as lessons
from app.services.user import avatar_url, display_name


def message_view(message):
    return {"id": message.id, "sender_id": message.sender_id,
            "text": message.text, "created_at": message.created_at}


def participant_view(user):
    return {"id": user.id, "name": display_name(user), "avatar_url": avatar_url(user), "role": user.role}


async def state(db, lesson_id):
    board = await boards.get(db, lesson_id)
    elements = await boards.active_elements(db, lesson_id) if board else []
    return {"revision": board.revision if board else 0, "background": board.background if board else "grid",
            "elements": [element.data for element in elements]}


async def snapshot(db, lesson):
    return jsonable_encoder({
        **await state(db, lesson.id),
        "chat": [message_view(message) for message in await chat.room_messages(db, lesson.id)],
        "participants": [participant_view(lesson.tutor)] + [participant_view(item.user) for item in lesson.participants],
    })


async def completed_snapshot(db, user, lesson_id):
    lesson = await lessons.own_lesson(db, user, lesson_id)
    if lesson.status != "completed":
        fail(409, "Материалы доступны после завершения занятия")
    return await snapshot(db, lesson)


async def save_chat(db, lesson, user, command):
    message = await chat.room_message(db, lesson.id, user.id, command.op_id)
    if message is None:
        message = ChatMessage(lesson_id=lesson.id, sender_id=user.id, op_id=command.op_id,
                              text=command.text, created_at=now())
        db.add(message)
        await db.commit()
    return jsonable_encoder({"type": "chat.message", "op_id": command.op_id, "message": message_view(message)})


def change(element, after):
    return {"id": str(element.id), "before": element.data if element.active else None, "after": after}


async def validate_file(db, lesson, user, element):
    if element.file_id is None:
        return
    file = await db.get(BoardFile, element.file_id)
    if not file or file.lesson_id != lesson.id:
        fail(404, "Файл не принадлежит занятию")
    if file.owner_id != user.id and not await boards.references_file(db, lesson.id, file.id):
        fail(404, "Файл ещё не добавлен на доску")
    if file.pages and not 1 <= (element.page or 0) <= file.pages:
        fail(422, "Выберите страницу PDF")
    if file.shared_page is not None and element.page != file.shared_page:
        fail(422, "Доступна только вставленная страница")


async def changes_for(db, board, lesson, user, command):
    if command.action == "background":
        if user.id != lesson.tutor_id:
            fail(403, "Фон выбирает репетитор")
        if not command.background:
            fail(422, "Выберите фон")
        return [{"id": "background", "before": board.background, "after": command.background}]
    if command.action == "clear":
        return [change(item, None) for item in await boards.active_elements(db, lesson.id)]
    if command.action in {"add", "update"}:
        if command.element is None:
            fail(422, "Укажите объект доски")
        await validate_file(db, lesson, user, command.element)
        element_id = command.element.id
        data = command.element.model_dump(mode="json", exclude_none=True)
    else:
        if command.element_id is None:
            fail(422, "Выберите объект доски")
        element_id, data = command.element_id, None
    element = await db.get(BoardElement, (lesson.id, element_id))
    if command.action == "add":
        if element is not None:
            fail(409, "Объект с таким идентификатором уже существует")
        return [{"id": str(element_id), "before": None, "after": data}]
    if not element or not element.active:
        fail(404, "Объект больше не находится на доске")
    return [change(element, data)]


async def apply(db, board, changes, undo=False):
    source, target = ("after", "before") if undo else ("before", "after")
    for item in changes:
        desired = item[target]
        if item["id"] == "background":
            if board.background != item[source]:
                fail(409, "Фон уже изменён другим участником")
            board.background = desired
            continue
        key = UUID(item["id"])
        element = await db.get(BoardElement, (board.lesson_id, key))
        current = element.data if element and element.active else None
        if current != item[source]:
            fail(409, "Объект уже изменён другим участником")
        if element is None:
            db.add(BoardElement(lesson_id=board.lesson_id, id=key, position=board.revision, data=desired))
        else:
            element.active = desired is not None
            if desired is not None:
                element.data = desired


async def edit(db, lesson, user, command):
    if await boards.repeated(db, lesson.id, user.id, command.op_id):
        return jsonable_encoder({"type": "board.state", "op_id": command.op_id, **await state(db, lesson.id)})
    board = await boards.get(db, lesson.id)
    if board is None:
        board = Board(lesson_id=lesson.id, background="grid", revision=0)
        db.add(board)
        await db.flush()
    board.revision += 1
    changes = []
    if command.action in {"undo", "redo"}:
        undo = command.action == "undo"
        previous = await boards.history(db, lesson.id, user.id, undo)
        if not previous:
            fail(409, "Нет действий для отмены" if undo else "Нет действий для повтора")
        await apply(db, board, previous.changes, undo)
        previous.state = "undone" if undo else "applied"
        previous.undone_at = board.revision if undo else None
    else:
        changes = await changes_for(db, board, lesson, user, command)
        await apply(db, board, changes)
        await boards.discard_redo(db, lesson.id, user.id)
    db.add(BoardOperation(lesson_id=lesson.id, author_id=user.id, op_id=command.op_id,
                          action=command.action, changes=changes))
    await db.flush()
    payload = {"type": "board.state", "op_id": command.op_id, **await state(db, lesson.id)}
    await db.commit()
    return jsonable_encoder(payload)
