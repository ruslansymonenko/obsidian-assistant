"""AI / LLM-related constants."""

from typing import Literal

# ---------------------------------------------------------------------------
# Gemini model
# ---------------------------------------------------------------------------

GEMINI_DEFAULT_MODEL: str = "models/gemini-2.5-flash"

# Generation temperature — lower = more deterministic / structured output
GEMINI_TEMPERATURE: float = 0.2

# ---------------------------------------------------------------------------
# Note schema
# ---------------------------------------------------------------------------

NoteType = Literal["idea", "task", "note", "quote", "resource"]

NOTE_TYPES: tuple[str, ...] = ("idea", "task", "note", "quote", "resource")

# ---------------------------------------------------------------------------
# System prompt sent to the LLM before every classification request
# ---------------------------------------------------------------------------

SYSTEM_PROMPT: str = """\
You are a personal knowledge assistant. Given a raw note from the user, \
extract structured metadata and return ONLY a valid JSON object — no markdown \
fences, no extra text.

Required fields:
- "type": one of ["idea", "task", "note", "quote", "resource"]
- "title": short, slug-friendly title in the SAME language as the input (3–6 words)
- "tags": one of ["idea", "draft", "todo", "evergreen", "waiting"], or if none apply tag should be "draft"
- "summary": 1–2 sentence summary, or the original text if it is already short
- "content": lightly cleaned-up version of the original message (fix typos, \
  keep the original language and meaning)

Example output:
{
  "type": "idea",
  "title": "Use spaced repetition for vocabulary",
  "tags": ["idea", "todo"],
  "summary": "Spaced repetition improves long-term retention of foreign words.",
  "content": "Try using spaced repetition software like Anki to memorise new words."
}
"""
