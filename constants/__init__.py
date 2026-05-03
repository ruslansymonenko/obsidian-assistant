"""
constants — centralised configuration values for AI Assistant.

Import from the sub-modules directly, or pull specific names from here.
"""

from constants.ai import (
    GEMINI_DEFAULT_MODEL,
    GEMINI_TEMPERATURE,
    NOTE_TYPES,
    SYSTEM_PROMPT,
)
from constants.app import APP_NAME, LOG_FORMAT, LOG_LEVEL
from constants.storage import (
    DATE_FORMAT,
    DEFAULT_OUTPUT_PATH,
    NOTES_SUBFOLDER,
    TIME_FORMAT,
)

__all__ = [
    # ai
    "GEMINI_DEFAULT_MODEL",
    "GEMINI_TEMPERATURE",
    "NOTE_TYPES",
    "SYSTEM_PROMPT",
    # app
    "APP_NAME",
    "LOG_FORMAT",
    "LOG_LEVEL",
    # storage
    "DATE_FORMAT",
    "DEFAULT_OUTPUT_PATH",
    "NOTES_SUBFOLDER",
    "TIME_FORMAT",
]
