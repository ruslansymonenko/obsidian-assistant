"""TelegramSourceModule — polls Telegram and emits message.received events."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from telegram import Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from core.base_module import BaseModule
from core.models import Message
from modules.source.base import AbstractSource

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

logger = logging.getLogger(__name__)


class TelegramSourceModule(AbstractSource):
    """
    Listens for text messages via the Telegram Bot API, converts each one
    into a unified Message, and emits the ``message.received`` event on the
    EventBus.

    Registered as ``"source"``.
    Depends on ``"config"`` and ``"event_bus"``.

    This module knows nothing about classifiers, storage, or processors.
    """

    name = "source"
    dependencies = ["config", "event_bus"]

    def __init__(self) -> None:
        self._token: str | None = None
        self._emit_message = None  # will be set in setup()

    async def setup(self, registry: "ServiceRegistry") -> None:
        from modules.config.module import ConfigModule
        from modules.event_bus.module import EventBusModule

        cfg: ConfigModule = registry.resolve("config")  # type: ignore[assignment]
        eb: EventBusModule = registry.resolve("event_bus")  # type: ignore[assignment]

        self._token = cfg.settings.telegram_bot_token
        # Capture only the bus emit callable — no direct reference to EventBusModule
        self._emit_message = eb.bus.emit

    async def _handle_update(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Convert a Telegram update into a Message and emit it on the EventBus."""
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
                "from_user": (
                    tg_message.from_user.to_dict() if tg_message.from_user else {}
                ),
            },
        )

        try:
            await self._emit_message("message.received", message=message)
            await tg_message.reply_text("Note saved.")
        except Exception:
            logger.exception("Failed to process message %s", tg_message.message_id)
            await tg_message.reply_text("Something went wrong. Please try again.")

    def start(self) -> None:
        """Build the Application and start long-polling (blocking call)."""
        assert self._token is not None, "TelegramSourceModule not set up"

        app = Application.builder().token(self._token).build()
        app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_update)
        )

        logger.info("Telegram bot is running. Press Ctrl+C to stop.")
        app.run_polling(drop_pending_updates=True)
