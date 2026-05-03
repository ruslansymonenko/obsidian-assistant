"""EventBus — named-event pub/sub for loose module coupling."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from typing import Any, Callable, Coroutine

logger = logging.getLogger(__name__)

# A handler is any async callable that accepts arbitrary keyword arguments.
Handler = Callable[..., Coroutine[Any, Any, None]]


class EventBus:
    """
    Simple async publish/subscribe event bus.

    Modules subscribe to named events and emit them without knowing who
    is listening::

        bus = EventBus()
        bus.subscribe("message.received", my_async_handler)
        await bus.emit("message.received", message=msg)
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event: str, handler: Handler) -> None:
        """Register *handler* to be called whenever *event* is emitted."""
        self._handlers[event].append(handler)
        logger.debug("Subscribed %r to event '%s'", handler, event)

    async def emit(self, event: str, **kwargs: Any) -> None:
        """
        Call all handlers subscribed to *event*, passing **kwargs**.

        Handlers are awaited sequentially.  Any exception in a handler is
        logged but does not prevent remaining handlers from running.
        """
        handlers = self._handlers.get(event, [])
        logger.debug("Emitting event '%s' to %d handler(s)", event, len(handlers))
        for handler in handlers:
            try:
                await handler(**kwargs)
            except Exception:
                logger.exception(
                    "Handler %r raised an exception for event '%s'", handler, event
                )
