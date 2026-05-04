"""ProcessorModule — orchestrates the Message → classify → store pipeline."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from core.base_module import BaseModule
from core.models import ClassifiedNote, Message
from modules.classifier.base import ClassifierUnavailableError

if TYPE_CHECKING:
    from core.registry import ServiceRegistry


logger = logging.getLogger(__name__)


class ProcessorModule(BaseModule):
    """
    Subscribes to the ``message.received`` event and processes each message:
      1. Classify with the configured classifier.
      2. Persist via the configured storage backend.

    If the classifier is entirely unavailable (ClassifierUnavailableError), a
    minimal draft note is saved from the raw user input and the error is
    re-raised so the transport layer can notify the user.

    Registered as ``"processor"``.
    Depends on ``"classifier"``, ``"storage"``, ``"event_bus"``.

    This module is intentionally source-agnostic: it knows nothing about
    Telegram or any other transport.  It communicates only through the EventBus.
    """

    name = "processor"
    dependencies = ["classifier", "storage", "event_bus"]

    async def setup(self, registry: "ServiceRegistry") -> None:
        from modules.classifier.base import AbstractClassifier
        from modules.event_bus.module import EventBusModule
        from modules.storage.base import AbstractStorage

        self._classifier: AbstractClassifier = registry.resolve("classifier")  # type: ignore[assignment]
        self._storage: AbstractStorage = registry.resolve("storage")  # type: ignore[assignment]

        eb: EventBusModule = registry.resolve("event_bus")  # type: ignore[assignment]
        eb.bus.subscribe("message.received", self._handle_message)

    async def _handle_message(self, message: Message) -> None:
        """Classify *message* and persist the result."""
        logger.info(
            "Processing message from '%s' at %s", message.source, message.timestamp
        )

        try:
            note = await self._classifier.classify(message.text)
        except ClassifierUnavailableError:
            # All AI models failed — build a minimal draft from the raw input
            # so the user's content is never lost.
            first_words = " ".join(message.text.split()[:5])
            note = ClassifiedNote(
                type="note",
                title=first_words,
                tags=["draft"],
                summary=message.text,
                content=message.text,
            )
            self._storage.write(
                timestamp=message.timestamp,
                title=note.title,
                note_type=note.type,
                tags=note.tags,
                content=note.content,
            )
            logger.warning(
                "Saved fallback draft note '%s' — AI classifier was unavailable.",
                note.title,
            )
            # Re-raise so the transport layer (e.g. Telegram) can notify the user.
            raise

        self._storage.write(
            timestamp=message.timestamp,
            title=note.title,
            note_type=note.type,
            tags=note.tags,
            content=note.content,
        )

        logger.info("Saved note '%s' [%s]", note.title, note.type)
