import asyncio

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.config import settings
from app.core.deps import user_from_cookie
from app.core.errors import fail
from app.core.security import ACCESS, allowed_origin
from app.database import Session
from app.realtime.manager import rooms
from app.schemas.board import BoardCommand, ChatCommand
from app.schemas.rtc import RtcCommand
from app.services import board, file

router = APIRouter()


def close_code(error):
    return {401: 4401, 409: 4409}.get(error.status_code, 4403)


async def room_user(db, socket, lesson_id, lock=False):
    user = await user_from_cookie(db, socket.cookies.get(ACCESS))
    lesson = await file.room_lesson(db, user, lesson_id, lock=lock)
    return user, lesson


@router.websocket("/ws/room/{lesson_id}")
async def room(socket: WebSocket, lesson_id: int):
    await socket.accept()
    if not allowed_origin(socket):
        await socket.close(code=4403)
        return
    try:
        async with rooms.lock(lesson_id):
            async with Session() as db:
                user, lesson = await room_user(db, socket, lesson_id)
                state = await board.snapshot(db, lesson)
            rooms.add(lesson_id, socket, user.id)
            await rooms.send(lesson_id, socket, {"type": "snapshot", **state,
                                               "ice_servers": settings.ice_servers})
        while True:
            try:
                message = await asyncio.wait_for(socket.receive_json(), timeout=4)
            except TimeoutError:
                async with Session() as db:
                    await room_user(db, socket, lesson_id)
                continue
            except ValueError:
                await rooms.send(lesson_id, socket, {"type": "error", "detail": "Ожидается сообщение JSON"})
                continue
            if not isinstance(message, dict):
                await rooms.send(lesson_id, socket, {"type": "error", "detail": "Ожидается объект JSON"})
                continue
            async with rooms.lock(lesson_id):
                async with Session() as db:
                    rtc = message.get("type") == "rtc"
                    user, lesson = await room_user(db, socket, lesson_id, lock=not rtc)
                    try:
                        if message.get("type") == "board":
                            response = await board.edit(db, lesson, user, BoardCommand.model_validate(message))
                        elif message.get("type") == "chat.send":
                            response = await board.save_chat(db, lesson, user, ChatCommand.model_validate(message))
                        elif rtc:
                            command = RtcCommand.model_validate(message)
                            description = command.signal.description
                            if description and (description.type == "offer") != (user.role == "tutor"):
                                fail(422, "Этот сигнал должен отправить другой участник")
                            response = {**command.model_dump(mode="json", exclude_none=True), "sender_id": user.id}
                        else:
                            fail(422, "Неизвестная команда")
                    except (HTTPException, ValidationError) as error:
                        await rooms.send(lesson_id, socket, {"type": "error", "op_id": message.get("op_id"),
                                                            "detail": getattr(error, "detail", "Проверьте поля команды")})
                        continue
                await rooms.publish(lesson_id, response, skip_user=user.id if rtc else None)
    except HTTPException as error:
        await socket.close(code=close_code(error))
    except WebSocketDisconnect:
        pass
    finally:
        rooms.remove(lesson_id, socket)
