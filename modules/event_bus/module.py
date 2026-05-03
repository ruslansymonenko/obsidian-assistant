"""EventBusModule — wraps the EventBus and exposes it via the registry."""

from __future__ import annotations

from typing import TYPE_CHECKING

from core.base_module import BaseModule
from core.event_bus import EventBus

if TYPE_CHECKING:
    from core.registry import ServiceRegistry


class EventBusModule(BaseModule):
    """
    Provides a shared EventBus instance to all other modules.

    Other modules retrieve it via::

        eb: EventBusModule = registry.resolve("event_bus")
        eb.bus.subscribe("some.event", handler)
        await eb.bus.emit("some.event", ...)
    """

    name = "event_bus"
    dependencies = []

    def __init__(self) -> None:
        self._bus: EventBus | None = None

    @property
    def bus(self) -> EventBus:
        if self._bus is None:
            raise RuntimeError("EventBusModule has not been set up yet.")
        return self._bus

    async def setup(self, registry: "ServiceRegistry") -> None:
        self._bus = EventBus()
