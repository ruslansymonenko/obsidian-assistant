import json
import logging
from dataclasses import dataclass
from typing import Literal

from google import genai
from google.genai import types as genai_types

logger = logging.getLogger(__name__)

NoteType = Literal["idea", "task", "note", "quote", "resource"]

_SYSTEM_PROMPT = """\
You are a personal knowledge assistant. Given a raw note from the user, \
extract structured metadata and return ONLY a valid JSON object — no markdown \
fences, no extra text.

Required fields:
- "type": one of ["idea", "task", "note", "quote", "resource"]
- "title": short, slug-friendly title in the SAME language as the input (3–6 words)
- "tags": array of 2–5 relevant lowercase tags
- "summary": 1–2 sentence summary, or the original text if it is already short
- "content": lightly cleaned-up version of the original message (fix typos, \
  keep the original language and meaning)

Example output:
{
  "type": "idea",
  "title": "Use spaced repetition for vocabulary",
  "tags": ["learning", "memory", "vocabulary"],
  "summary": "Spaced repetition improves long-term retention of foreign words.",
  "content": "Try using spaced repetition software like Anki to memorise new words."
}
"""


@dataclass
class ClassifiedNote:
    type: NoteType
    title: str
    tags: list[str]
    summary: str
    content: str


class Classifier:
    """Sends a raw text note to Gemini and parses the structured response."""

    def __init__(self, api_key: str, model_name: str = "models/gemini-2.5-flash") -> None:
        self._client = genai.Client(api_key=api_key)
        self._model_name = model_name
        self._config = genai_types.GenerateContentConfig(temperature=0.2)

    async def classify(self, text: str) -> ClassifiedNote:
        """
        Call the Gemini API and parse the JSON response into a ClassifiedNote.
        Raises ValueError if the response cannot be parsed.
        """
        prompt = f"{_SYSTEM_PROMPT}\n\nUser note:\n{text}"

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
