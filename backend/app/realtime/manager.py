import asyncio
from collections import defaultdict
from weakref import WeakValueDictionary

from starlette.websockets import WebSocket, WebSocketDisconnect


class Channel:
    def __init__(self):
        self.connections: dict[int, dict[WebSocket, int]] = defaultdict(dict)
        self.locks: WeakValueDictionary[int, asyncio.Lock] = WeakValueDictionary()

    def lock(self, key):
        lock = self.locks.get(key)
        if lock is None:
            lock = self.locks[key] = asyncio.Lock()
        return lock

    def add(self, key, socket, user_id):
        self.connections[key][socket] = user_id

    def remove(self, key, socket):
        if key in self.connections:
            self.connections[key].pop(socket, None)
            if not self.connections[key]:
                del self.connections[key]

    async def send(self, key, socket, payload):
        try:
            await asyncio.wait_for(socket.send_json(payload), timeout=.7)
        except (OSError, RuntimeError, TimeoutError, WebSocketDisconnect):
            self.remove(key, socket)
            try:
                await socket.close(code=1011)
            except (OSError, RuntimeError, WebSocketDisconnect):
                pass

    async def publish(self, key, payload, skip=None, skip_user=None):
        await asyncio.gather(*(self.send(key, socket, payload)
                               for socket, user_id in tuple(self.connections.get(key, {}).items())
                               if socket is not skip and user_id != skip_user))

    async def close(self, key, code):
        for socket in tuple(self.connections.get(key, {})):
            self.remove(key, socket)
            try:
                await socket.close(code=code)
            except (OSError, RuntimeError, WebSocketDisconnect):
                pass


rooms = Channel()
users = Channel()
