"""GeminiClassifierModule — Gemini-backed classifier implementation."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import TYPE_CHECKING

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types

from constants.ai import (
    GEMINI_DEFAULT_MODEL,
    GEMINI_FALLBACK_MODELS,
    GEMINI_RETRY_DELAY,
    GEMINI_TEMPERATURE,
    SYSTEM_PROMPT,
)
from core.models import ClassifiedNote
from modules.classifier.base import AbstractClassifier, ClassifierUnavailableError

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

logger = logging.getLogger(__name__)


class GeminiClassifierModule(AbstractClassifier):
    """
    Sends a raw text note to the Gemini API and parses the structured response.

    Registered as ``"classifier"``.  Depends on ``"config"`` for the API key.
    On a 503 UNAVAILABLE response, automatically retries with each model in
    GEMINI_FALLBACK_MODELS before raising ClassifierUnavailableError.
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
        self._config = genai_types.GenerateContentConfig(temperature=self._temperature)

    async def _call_gemini_with_fallback(self, prompt: str) -> str:
        """
        Iterate through GEMINI_FALLBACK_MODELS, retrying on 503 UNAVAILABLE.

        Returns the raw text from the first successful response.
        Raises ClassifierUnavailableError if every model fails with 503,
        or immediately on a non-503 server error or network failure.
        """
        assert self._client is not None, "GeminiClassifierModule not set up"
        assert self._config is not None, "GeminiClassifierModule not set up"

        last_exc: Exception | None = None

        for model_name in GEMINI_FALLBACK_MODELS:
            try:
                logger.info("Calling Gemini model: %s", model_name)
                response = await self._client.aio.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=self._config,
                )
                # Successful response — return immediately.
                logger.debug("Gemini model %s responded successfully.", model_name)
                return response.text

            except genai_errors.ServerError as exc:
                # Only 503 UNAVAILABLE warrants trying the next fallback model.
                # Any other 5xx (e.g. 500 Internal) is re-raised immediately.
                if exc.code != 503:
                    logger.error(
                        "Non-retryable server error from model %s (HTTP %s): %s",
                        model_name,
                        exc.code,
                        exc,
                    )
                    raise

                logger.warning(
                    "Model %s returned 503 UNAVAILABLE: %s — switching to next fallback.",
                    model_name,
                    exc,
                )
                last_exc = exc

                # Brief pause before trying the next model.
                await asyncio.sleep(GEMINI_RETRY_DELAY)

            except Exception as exc:
                # Network / connection errors won't be resolved by switching models.
                logger.error(
                    "Unexpected error calling Gemini model %s: %s", model_name, exc
                )
                raise ClassifierUnavailableError(
                    f"Network or unexpected error contacting Gemini: {exc}"
                ) from exc

        # All models exhausted — surface as a typed, catchable error.
        raise ClassifierUnavailableError(
            "All Gemini fallback models returned 503 UNAVAILABLE."
        ) from last_exc

    async def classify(self, text: str) -> ClassifiedNote:
        """Call the Gemini API with fallback and parse the JSON response into a ClassifiedNote."""
        prompt = f"{SYSTEM_PROMPT}\n\nUser note:\n{text}"

        # _call_gemini_with_fallback raises ClassifierUnavailableError on total failure;
        # let it propagate — the processor will handle draft saving.
        raw_json = await self._call_gemini_with_fallback(prompt)
        raw_json = raw_json.strip()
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
