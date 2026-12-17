import asyncio

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from app.core.deps import user_from_cookie
from app.core.security import ACCESS, allowed_origin
from app.database import Session
from app.realtime.manager import users

router = APIRouter()


@router.websocket("/ws/user")
async def user_feed(socket: WebSocket):
    await socket.accept()
    if not allowed_origin(socket):
        await socket.close(code=4403)
        return
    user_id = None
    try:
        async with Session() as db:
            user = await user_from_cookie(db, socket.cookies.get(ACCESS))
            user_id = user.id
        async with users.lock(user_id):
            users.add(user_id, socket, user_id)
            await users.send(user_id, socket, {"type": "ready"})
        while True:
            try:
                payload = await asyncio.wait_for(socket.receive(), timeout=12)
                if payload["type"] == "websocket.disconnect":
                    break
            except TimeoutError:
                pass
            async with Session() as db:
                await user_from_cookie(db, socket.cookies.get(ACCESS))
    except HTTPException:
        await socket.close(code=4401)
    except WebSocketDisconnect:
        pass
    finally:
        if user_id is not None:
            users.remove(user_id, socket)
