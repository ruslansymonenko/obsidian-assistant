import json
import logging
from dataclasses import dataclass

from google import genai
from google.genai import types as genai_types

from constants.ai import GEMINI_DEFAULT_MODEL, GEMINI_TEMPERATURE, NoteType, SYSTEM_PROMPT

logger = logging.getLogger(__name__)


@dataclass
class ClassifiedNote:
    type: NoteType
    title: str
    tags: list[str]
    summary: str
    content: str


class Classifier:
    """Sends a raw text note to Gemini and parses the structured response."""

    def __init__(
        self,
        api_key: str,
        model_name: str = GEMINI_DEFAULT_MODEL,
        temperature: float = GEMINI_TEMPERATURE,
    ) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model_name = model_name
        self._config = genai_types.GenerateContentConfig(temperature=temperature)

    async def classify(self, text: str) -> ClassifiedNote:
        """
        Call the Gemini API and parse the JSON response into a ClassifiedNote.
        Raises ValueError if the response cannot be parsed.
        """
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
            raise ValueError(f"Gemini returned non-JSON response: {raw_json!r}") from exc

        return ClassifiedNote(
            type=data.get("type", "note"),
            title=data.get("title", "Untitled"),
            tags=data.get("tags", []),
            summary=data.get("summary", ""),
            content=data.get("content", text),
        )
