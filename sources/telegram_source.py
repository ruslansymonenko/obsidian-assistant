import logging
from datetime import datetime, timezone
from typing import Callable, Awaitable

from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

from core.models import Message
from sources.base import BaseSource

logger = logging.getLogger(__name__)


class TelegramSource(BaseSource):
    """
    Listens for text messages via the Telegram Bot API and converts
    each one into a unified Message before handing off to the processor.

    The processor callable is injected so this class stays decoupled
    from any business logic.
    """

    def __init__(
        self,
        token: str,
        processor: Callable[[Message], Awaitable[None]],
    ) -> None:
        self._token = token
        self._processor = processor

    async def _handle_message(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Convert a Telegram update into a Message and forward to the processor."""
        tg_message = update.message

        if tg_message is None or not tg_message.text:
            return

        message = Message(
            text=tg_message.text,
            source="telegram",
            timestamp=tg_message.date.astimezone(timezone.utc).replace(tzinfo=None),
            raw={
                "message_id": tg_message.message_id,
                "chat_id": tg_message.chat_id,
                "from_user": tg_message.from_user.to_dict() if tg_message.from_user else {},
            },
        )

        try:
            await self._processor(message)
            await tg_message.reply_text("Saved to your vault.")
        except Exception:
            logger.exception("Failed to process message %s", tg_message.message_id)
            await tg_message.reply_text("Something went wrong. Please try again.")

    def start(self) -> None:
        """Build the Application and start long-polling (blocking call)."""
        app = (
            Application.builder()
            .token(self._token)
            .build()
        )

        app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_message)
        )

        logger.info("Telegram bot is running. Press Ctrl+C to stop.")
        app.run_polling(drop_pending_updates=True)
