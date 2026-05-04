"""TelegramSourceModule — polls Telegram and emits message.received events."""

from __future__ import annotations

import asyncio
import logging
import os
import tempfile
from datetime import timezone
from typing import TYPE_CHECKING

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from core.models import Message
from modules.classifier.base import ClassifierUnavailableError
from modules.source.base import AbstractSource

if TYPE_CHECKING:
    from core.registry import ServiceRegistry
    from modules.speech.base import AbstractSpeech

logger = logging.getLogger(__name__)

# Message sent to the user when every AI model is unavailable.
_FALLBACK_REPLY = (
    "AI processing was temporarily unavailable — your note has been saved as a draft. "
    "You can review or update it later. \U0001f4dd"
)


async def _keep_typing(update: Update) -> None:
    """
    Repeatedly send the ``typing`` chat action every 4 seconds.

    Run as an asyncio.Task; cancel it once the actual response is ready.
    This covers the full wait — including model switching during fallback.
    """
    chat = update.effective_chat
    if chat is None:
        return
    try:
        while True:
            await chat.send_action(ChatAction.TYPING)
            # Telegram's typing indicator expires after ~5 s, so refresh before then.
            await asyncio.sleep(4)
    except asyncio.CancelledError:
        pass  # normal shutdown — task was cancelled by the caller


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
        self._speech: AbstractSpeech | None = None  # optional — may be absent

    async def setup(self, registry: "ServiceRegistry") -> None:
        from modules.config.module import ConfigModule
        from modules.event_bus.module import EventBusModule

        cfg: ConfigModule = registry.resolve("config")  # type: ignore[assignment]
        eb: EventBusModule = registry.resolve("event_bus")  # type: ignore[assignment]

        # Capture only the bus emit callable — no direct reference to EventBusModule
        self._emit_message = eb.bus.emit

        # Resolve speech module if available — no hard dependency
        try:
            self._speech = registry.resolve("speech")  # type: ignore[assignment]
        except KeyError:
            logger.warning(
                "Speech module not registered — voice messages will not be transcribed."
            )
            self._speech = None

        self._app = Application.builder().token(cfg.settings.telegram_bot_token).build()
        self._app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_update)
        )
        self._app.add_handler(MessageHandler(filters.VOICE, self._handle_voice))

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

        # Show typing indicator while we wait for AI processing (including retries).
        typing_task = asyncio.create_task(_keep_typing(update))
        try:
            await self._emit_message("message.received", message=message)
            await tg_message.reply_text("Note saved.")
        except ClassifierUnavailableError:
            # Processor already saved a draft — just inform the user.
            logger.warning(
                "Sending fallback notification for message %s", tg_message.message_id
            )
            await tg_message.reply_text(_FALLBACK_REPLY)
        except Exception:
            logger.exception("Failed to process message %s", tg_message.message_id)
            await tg_message.reply_text("Something went wrong. Please try again.")
        finally:
            # Stop the typing animation regardless of outcome.
            typing_task.cancel()
            await asyncio.shield(typing_task)

    async def _handle_voice(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        """Download a voice message, transcribe it, then emit as a regular Message."""
        tg_message = update.message

        if tg_message is None:
            return

        if self._speech is None:
            await tg_message.reply_text("Voice transcription is not available.")
            return

        tmp_path: str | None = None
        try:
            voice_file = await tg_message.voice.get_file()
            with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
                tmp_path = tmp.name
            await voice_file.download_to_drive(tmp_path)

            transcribed_text = await self._speech.transcribe(tmp_path)
        except Exception:
            logger.exception(
                "Failed to transcribe voice message %s", tg_message.message_id
            )
            await tg_message.reply_text(
                "Something went wrong during transcription. Please try again."
            )
            return
        finally:
            if tmp_path is not None and os.path.exists(tmp_path):
                os.remove(tmp_path)

        if not transcribed_text:
            await tg_message.reply_text("Could not transcribe the voice message.")
            return

        message = Message(
            text=transcribed_text,
            source="telegram",
            timestamp=tg_message.date.astimezone(timezone.utc).replace(tzinfo=None),
            raw={
                "message_id": tg_message.message_id,
                "chat_id": tg_message.chat_id,
                "from_user": (
                    tg_message.from_user.to_dict() if tg_message.from_user else {}
                ),
                "voice": True,
            },
        )

        # Show typing indicator while AI processes the transcribed text.
        typing_task = asyncio.create_task(_keep_typing(update))
        try:
            await self._emit_message("message.received", message=message)
            await tg_message.reply_text("Note saved.")
        except ClassifierUnavailableError:
            logger.warning(
                "Sending fallback notification for voice message %s",
                tg_message.message_id,
            )
            await tg_message.reply_text(_FALLBACK_REPLY)
        except Exception:
            logger.exception(
                "Failed to process voice message %s", tg_message.message_id
            )
            await tg_message.reply_text("Something went wrong. Please try again.")
        finally:
            typing_task.cancel()
            await asyncio.shield(typing_task)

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
