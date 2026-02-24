from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections organized by channel."""

    def __init__(self):
        self._connections: dict[str, list[WebSocket]] = defaultdict(list)

    async def connect(self, websocket: WebSocket, channel: str = "dashboard"):
        await websocket.accept()
        self._connections[channel].append(websocket)
        logger.info("WebSocket connected to channel: %s (total: %d)", channel, len(self._connections[channel]))

    def disconnect(self, websocket: WebSocket, channel: str = "dashboard"):
        if websocket in self._connections[channel]:
            self._connections[channel].remove(websocket)
        logger.info("WebSocket disconnected from channel: %s", channel)

    async def broadcast(self, channel: str, data: dict[str, Any]):
        """Send data to all connections on a channel."""
        message = json.dumps(data, default=str)
        dead = []
        for ws in self._connections[channel]:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws, channel)

    async def send_personal(self, websocket: WebSocket, data: dict[str, Any]):
        try:
            await websocket.send_text(json.dumps(data, default=str))
        except Exception:
            pass

    def get_connection_count(self, channel: str | None = None) -> int:
        if channel:
            return len(self._connections[channel])
        return sum(len(conns) for conns in self._connections.values())


# Singleton
ws_manager = ConnectionManager()
