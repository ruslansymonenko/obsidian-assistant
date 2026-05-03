"""AbstractStorage — interface that every storage backend must satisfy."""

from abc import ABC, abstractmethod
from datetime import datetime

from core.base_module import BaseModule


class AbstractStorage(BaseModule, ABC):
    """
    Shared interface for all storage backends.

    Concrete implementations (e.g. MarkdownStorageModule) inherit from this
    and are registered under the name ``"storage"``.  The rest of the system
    depends only on this interface.
    """

    @abstractmethod
    def write(
        self,
        timestamp: datetime,
        title: str,
        note_type: str,
        tags: list[str],
        content: str,
    ) -> None:
        """Persist a single classified note entry."""
