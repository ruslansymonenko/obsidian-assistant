"""AbstractSource — interface that every input source must satisfy."""

from abc import ABC, abstractmethod

from core.base_module import BaseModule


class AbstractSource(BaseModule, ABC):
    """
    Shared interface for all input sources.

    Concrete implementations (e.g. TelegramSourceModule) inherit from this
    and are registered under the name ``"source"``.
    """

    @abstractmethod
    async def run(self) -> None:
        """Begin listening for incoming messages (long-running coroutine)."""
