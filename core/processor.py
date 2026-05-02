import logging

from ai.classifier import Classifier
from core.models import Message
from core.vault_writer import VaultWriter

logger = logging.getLogger(__name__)


class Processor:
    """
    Orchestrates the core note-capture pipeline:
      Message → classify with AI → write to vault.

    This class is intentionally source-agnostic: it only depends on
    the unified Message model, never on Telegram or any other transport.
    """

    def __init__(self, classifier: Classifier, vault_writer: VaultWriter) -> None:
        self._classifier = classifier
        self._vault_writer = vault_writer

    async def process(self, message: Message) -> None:
        """Classify the incoming message and persist it to the vault."""
        logger.info(
            "Processing message from '%s' at %s", message.source, message.timestamp
        )

        note = await self._classifier.classify(message.text)

        self._vault_writer.write(
            timestamp=message.timestamp,
            title=note.title,
            note_type=note.type,
            tags=note.tags,
            content=note.content,
        )

        logger.info("Saved note '%s' [%s]", note.title, note.type)
