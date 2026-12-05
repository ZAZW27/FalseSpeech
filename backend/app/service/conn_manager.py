from fastapi import WebSocket
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[int, set[WebSocket]] = {}

    async def connect(self, user_id: int, websocket: WebSocket) -> bool:
        conns = self.active_connections.setdefault(user_id, set())
        conns.add(websocket)
        return True

    def disconnect(self, user_id: int, websocket: WebSocket | None = None):
        conns = self.active_connections.get(user_id)
        if not conns:
            return
        if websocket is None:
            del self.active_connections[user_id]
            return
        conns.discard(websocket)
        if not conns:
            del self.active_connections[user_id]


manager = ConnectionManager()
