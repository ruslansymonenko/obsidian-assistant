"""
NoteWriter — persists classified notes to daily Markdown log files.

Storage layout:  <output_root>/<NOTES_SUBFOLDER>/YYYY-MM-DD.md

Each entry is appended so a single file collects all notes for the day.
The writer is intentionally storage-agnostic: it knows nothing about
Telegram, Obsidian, or any other external system.
"""

import logging
from datetime import datetime
from pathlib import Path

from constants.storage import DATE_FORMAT, NOTES_SUBFOLDER, TIME_FORMAT

logger = logging.getLogger(__name__)


class NoteWriter:
    """
    Writes classified notes to daily Markdown files under
    ``<output_path>/<NOTES_SUBFOLDER>/YYYY-MM-DD.md``.
    """

    def __init__(self, output_path: str | Path) -> None:
        self._base_dir = Path(output_path) / NOTES_SUBFOLDER
        self._base_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Notes folder ready: %s", self._base_dir.resolve())

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _daily_file(self, date: datetime) -> Path:
        return self._base_dir / f"{date.strftime(DATE_FORMAT)}.md"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def write(
        self,
        timestamp: datetime,
        title: str,
        note_type: str,
        tags: list[str],
        content: str,
    ) -> None:
        """Append a single note entry to the daily log file."""
        file_path = self._daily_file(timestamp)
        tags_str = ", ".join(f"#{t}" for t in tags)
        time_str = timestamp.strftime(TIME_FORMAT)

        entry = (
            f"\n"
            f"{time_str} — {title}\n"
            f"type: {note_type} | tags: {tags_str}\n"
            f"{content}\n"
        )

        if not file_path.exists():
            date_header = f"# {timestamp.strftime(DATE_FORMAT)}\n"
            file_path.write_text(date_header, encoding="utf-8")
            logger.debug("Created new daily log: %s", file_path)

        with file_path.open("a", encoding="utf-8") as fh:
            fh.write(entry)

        logger.debug("Appended note '%s' to %s", title, file_path)
