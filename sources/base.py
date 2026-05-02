from abc import ABC, abstractmethod


class BaseSource(ABC):
    """
    Abstract base class for all input sources.

    Any new source (CLI, webhook, email, etc.) must subclass this
    and implement `start()`. The core processor is injected at construction
    time so sources never depend on each other.
    """

    @abstractmethod
    def start(self) -> None:
        """Begin listening for incoming messages and dispatch them to the processor."""
        ...
