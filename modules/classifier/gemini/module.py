"""GeminiClassifierModule — Gemini-backed classifier implementation."""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from google import genai
from google.genai import types as genai_types

from constants.ai import GEMINI_DEFAULT_MODEL, GEMINI_TEMPERATURE, SYSTEM_PROMPT
from core.models import ClassifiedNote
from modules.classifier.base import AbstractClassifier

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

logger = logging.getLogger(__name__)


class GeminiClassifierModule(AbstractClassifier):
    """
    Sends a raw text note to the Gemini API and parses the structured response.

    Registered as ``"classifier"``.  Depends on ``"config"`` for the API key.
    """

    name = "classifier"
    dependencies = ["config"]

    def __init__(
        self,
        model_name: str = GEMINI_DEFAULT_MODEL,
        temperature: float = GEMINI_TEMPERATURE,
    ) -> None:
        self._model_name = model_name
        self._temperature = temperature
        self._client: genai.Client | None = None
        self._config: genai_types.GenerateContentConfig | None = None

    async def setup(self, registry: "ServiceRegistry") -> None:
        from modules.config.module import ConfigModule

        cfg: ConfigModule = registry.resolve("config")  # type: ignore[assignment]
        self._client = genai.Client(api_key=cfg.settings.gemini_api_key)
        self._config = genai_types.GenerateContentConfig(
            temperature=self._temperature
        )

    async def classify(self, text: str) -> ClassifiedNote:
        """Call the Gemini API and parse the JSON response into a ClassifiedNote."""
        assert self._client is not None, "GeminiClassifierModule not set up"
        assert self._config is not None, "GeminiClassifierModule not set up"

        prompt = f"{SYSTEM_PROMPT}\n\nUser note:\n{text}"

        response = await self._client.aio.models.generate_content(
            model=self._model_name,
            contents=prompt,
            config=self._config,
        )

        raw_json = response.text.strip()
        logger.debug("Gemini raw response: %s", raw_json)

        # Strip markdown code fences if present (e.g. ```json ... ```)
        if raw_json.startswith("```"):
            raw_json = raw_json.split("\n", 1)[-1]
            raw_json = raw_json.rsplit("```", 1)[0].strip()

        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Gemini returned non-JSON response: {raw_json!r}"
            ) from exc

        return ClassifiedNote(
            type=data.get("type", "note"),
            title=data.get("title", "Untitled"),
            tags=data.get("tags", []),
            summary=data.get("summary", ""),
            content=data.get("content", text),
        )
