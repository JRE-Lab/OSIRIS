from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from typing import Any, Callable, Coroutine

logger = logging.getLogger(__name__)

# Type alias for async event handlers
EventHandler = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]


class EventBus:
    """In-process async pub/sub for cross-module correlation.

    Modules publish events (e.g. "entity.created", "signal.new", "alert.triggered")
    and other modules subscribe to react.
    """

    def __init__(self):
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self._history: list[dict[str, Any]] = []
        self._max_history = 1000

    def subscribe(self, event_type: str, handler: EventHandler):
        self._handlers[event_type].append(handler)
        logger.debug("Subscribed to %s: %s", event_type, handler.__qualname__)

    def unsubscribe(self, event_type: str, handler: EventHandler):
        if handler in self._handlers[event_type]:
            self._handlers[event_type].remove(handler)

    async def publish(self, event_type: str, data: dict[str, Any]):
        event = {"type": event_type, "data": data}
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

        handlers = self._handlers.get(event_type, [])
        if not handlers:
            return

        tasks = []
        for handler in handlers:
            try:
                tasks.append(asyncio.create_task(handler(data)))
            except Exception:
                logger.exception("Failed to create task for handler %s", handler.__qualname__)

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error("Event handler error for %s: %s", event_type, result)

    def get_recent(self, event_type: str | None = None, limit: int = 50) -> list[dict]:
        if event_type:
            filtered = [e for e in self._history if e["type"] == event_type]
        else:
            filtered = self._history
        return filtered[-limit:]


# Singleton
event_bus = EventBus()
