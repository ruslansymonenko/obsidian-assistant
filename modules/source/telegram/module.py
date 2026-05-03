"""TelegramSourceModule — polls Telegram and emits message.received events."""

from __future__ import annotations

import asyncio
import logging
from datetime import timezone
from typing import TYPE_CHECKING

from telegram import Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters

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
        self._app: Application | None = None
        self._emit_message = None  # will be set in setup()

    async def setup(self, registry: "ServiceRegistry") -> None:
        from modules.config.module import ConfigModule
        from modules.event_bus.module import EventBusModule

        cfg: ConfigModule = registry.resolve("config")  # type: ignore[assignment]
        eb: EventBusModule = registry.resolve("event_bus")  # type: ignore[assignment]

        # Capture only the bus emit callable — no direct reference to EventBusModule
        self._emit_message = eb.bus.emit

        self._app = Application.builder().token(cfg.settings.telegram_bot_token).build()
        self._app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_update)
        )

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

    async def run(self) -> None:
        """Start long-polling under the shared event loop (non-blocking to other modules)."""
        assert self._app is not None, "TelegramSourceModule not set up"
        logger.info("Telegram bot starting.")
        async with self._app:
            await self._app.updater.start_polling(drop_pending_updates=True)
            await self._app.start()
            # Yield indefinitely — cancelled externally via asyncio.gather cancellation.
            await asyncio.Event().wait()
            await self._app.updater.stop()
            await self._app.stop()

    async def teardown(self) -> None:
        """Nothing to do — run() cleans up inside its own async-context-manager."""
        logger.debug("TelegramSourceModule teardown (no-op).")
