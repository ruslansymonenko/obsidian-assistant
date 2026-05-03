"""FasterWhisperSpeechModule — local speech-to-text using faster-whisper."""

from __future__ import annotations

import asyncio
import logging
from functools import partial
from typing import TYPE_CHECKING

from modules.speech.base import AbstractSpeech

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

logger = logging.getLogger(__name__)

_MODEL_SIZE = "small"


class FasterWhisperSpeechModule(AbstractSpeech):
    """
    Speech-to-text module backed by faster-whisper running locally on CPU.

    The model is downloaded and loaded during ``setup()`` so that per-request
    latency stays minimal.  Transcription is offloaded to a thread-pool executor
    to avoid blocking the async event loop.

    Registered as ``"speech"``.
    No hard dependencies on other modules.
    """

    name = "speech"

    def __init__(self) -> None:
        self._model = None

    async def setup(self, registry: "ServiceRegistry") -> None:
        """Load the faster-whisper model in a thread pool (blocking download/init)."""
        logger.info("Loading faster-whisper model '%s' …", _MODEL_SIZE)
        loop = asyncio.get_event_loop()
        self._model = await loop.run_in_executor(None, self._load_model)
        logger.info("faster-whisper model '%s' ready.", _MODEL_SIZE)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def transcribe(self, audio_path: str) -> str:
        """Transcribe *audio_path* and return the full transcript as a string."""
        assert self._model is not None, "FasterWhisperSpeechModule not set up"
        loop = asyncio.get_event_loop()
        text = await loop.run_in_executor(
            None, partial(self._run_transcribe, audio_path)
        )
        return text

    # ------------------------------------------------------------------
    # Private helpers (called inside executor threads)
    # ------------------------------------------------------------------

    @staticmethod
    def _load_model():
        from faster_whisper import WhisperModel  # imported here to defer heavy load

        return WhisperModel(_MODEL_SIZE, device="cpu", compute_type="int8")

    def _run_transcribe(self, audio_path: str) -> str:
        segments, _info = self._model.transcribe(audio_path, beam_size=5)
        return " ".join(segment.text.strip() for segment in segments).strip()

    # ------------------------------------------------------------------
    # Teardown
    # ------------------------------------------------------------------

    async def teardown(self) -> None:
        self._model = None
        logger.debug("FasterWhisperSpeechModule torn down.")
