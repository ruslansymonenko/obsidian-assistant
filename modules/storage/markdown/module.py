"""MarkdownStorageModule — stores classified notes as daily Markdown files."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from constants.storage import DATE_FORMAT, NOTES_SUBFOLDER, TIME_FORMAT
from modules.storage.base import AbstractStorage

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

logger = logging.getLogger(__name__)


class MarkdownStorageModule(AbstractStorage):
    """
    Writes classified notes to daily Markdown files under
    ``<output_path>/<NOTES_SUBFOLDER>/ai-YYYY-MM-DD.md``.

    Registered as ``"storage"``.  Depends on ``"config"`` for the output path.
    """

    name = "storage"
    dependencies = ["config"]

    def __init__(self) -> None:
        self._base_dir: Path | None = None

    async def setup(self, registry: "ServiceRegistry") -> None:
        from modules.config.module import ConfigModule

        cfg: ConfigModule = registry.resolve("config")  # type: ignore[assignment]
        self._base_dir = Path(cfg.settings.output_path) / NOTES_SUBFOLDER
        self._base_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Notes folder ready: %s", self._base_dir.resolve())

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _daily_file(self, date: datetime) -> Path:
        assert self._base_dir is not None
        return self._base_dir / f"ai-{date.strftime(DATE_FORMAT)}.md"

    # ------------------------------------------------------------------
    # AbstractStorage interface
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
            note_file_header = (
                f"# AI Assistant Notes for {timestamp.strftime(DATE_FORMAT)}\n"
            )
            file_path.write_text(note_file_header, encoding="utf-8")
            logger.debug("Created new daily log: %s", file_path)

        with file_path.open("a", encoding="utf-8") as fh:
            fh.write(entry)

        logger.debug("Appended note '%s' to %s", title, file_path)
