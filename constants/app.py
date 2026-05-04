"""Application-level constants."""

import logging
from pathlib import Path

APP_NAME: str = "ai-assistant"

# Logging — format is handled by Rich; only the level is kept here.
LOG_LEVEL: int = logging.INFO

# Structured JSON log file written by LoggerModule and read by the /logs endpoint.
LOG_DIR: Path = Path("logs")
LOG_FILE: Path = LOG_DIR / "app.jsonl"
