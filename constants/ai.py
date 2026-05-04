"""AI / LLM-related constants."""

from typing import Literal

# ---------------------------------------------------------------------------
# Gemini model
# ---------------------------------------------------------------------------

GEMINI_DEFAULT_MODEL: str = "models/gemini-2.5-flash"

# Ordered fallback chain tried in sequence on 503 UNAVAILABLE responses.
# The primary model is included first so the list is the single source of truth.
GEMINI_FALLBACK_MODELS: list[str] = [
    "models/gemini-2.5-flash",  # primary
    "models/gemini-2.5-flash-lite",  # fallback 1  # verify this ID
    "models/gemini-2.0-flash",  # fallback 2
    "models/gemini-2.0-flash-lite",  # fallback 3  # verify this ID
]

# Seconds to wait between model retries to avoid hammering the API.
GEMINI_RETRY_DELAY: float = 1.5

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
- "tags": array, each from ["idea", "draft", "todo", "evergreen", "waiting"]; \
  default to ["draft"] if none apply
- "summary": 1–2 sentence summary, or the original text if it is already short
- "content": lightly cleaned-up version of the original message (fix typos, \
  keep the original language and meaning)
- "ai_context": OPTIONAL field (include ONLY if you can infer useful context beyond what the user wrote; see rules below)

Optional field (include ONLY if you can infer useful context beyond what the user wrote):
- "ai_context": 1–2 sentences. Interpret the note's likely intent and suggest \
  a concrete next step or related action. Ask yourself: Why did the user write this? \
  What might they want to do with it? Is it something to read, buy, watch, track, \
  or follow up on? Be specific and actionable, not generic.

Rules for "ai_context":
- INCLUDE it when: the note is brief/ambiguous and context adds real value \
  (e.g. a book title → suggest adding to reading list; a person's name → \
  suggest creating a contact or follow-up task; a URL → suggest saving as resource)
- SKIP it when: the note is already self-explanatory and no useful action can be inferred
- Write in the SAME language as the input
- Do NOT restate what the user wrote — add something new

Example input: "book the blade itself"
Example output:
{
  "type": "note",
  "title": "Book The Blade Itself",
  "tags": ["draft"],
  "summary": "Book \"The Blade Itself\" from the series \"The First Law\" by Joe Abercrombie.",
  "content": "Book \"The Blade Itself\"",
  "ai_context": "It seems you want to read this book — you might want to add it to your reading list and note where to find or buy it."
}

Example input: "Use spaced repetition for vocabulary"
Example output:
{
  "type": "idea",
  "title": "Spaced repetition for vocabulary",
  "tags": ["idea", "todo"],
  "summary": "Spaced repetition improves long-term retention of foreign words.",
  "content": "Try using spaced repetition software like Anki to memorise new words.",
  "ai_context": "This looks like a learning strategy idea — consider creating a task to set up Anki and add it to your language-learning workflow."
}
"""
