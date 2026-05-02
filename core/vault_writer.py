import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


class VaultWriter:
    """
    Persists classified notes to daily markdown log files inside the vault.

    File layout:  <vault_root>/obsidian_assistant/YYYY-MM-DD.md
    Each note is appended so a single file collects all entries for the day.
    """

    def __init__(self, vault_path: str | Path) -> None:
        self._base_dir = Path(vault_path) / "obsidian_assistant"
        self._base_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Vault folder ready: %s", self._base_dir.resolve())

    def _daily_file(self, date: datetime) -> Path:
        return self._base_dir / f"{date.strftime('%Y-%m-%d')}.md"

    def write(
        self,
        timestamp: datetime,
        title: str,
        note_type: str,
        tags: list[str],
        content: str,
    ) -> None:
        """Append a single note entry to today's daily log file."""
        file_path = self._daily_file(timestamp)
        tags_str = ", ".join(f"#{t}" for t in tags)
        time_str = timestamp.strftime("%H:%M")

        entry = (
            f"\n"
            f"{time_str} — {title}\n"
            f"type: {note_type} | tags: {tags_str}\n"
            f"{content}\n"
        )

        if not file_path.exists():
            date_header = f"# {timestamp.strftime('%Y-%m-%d')}\n"
            file_path.write_text(date_header, encoding="utf-8")
            logger.debug("Created new daily log: %s", file_path)

        with file_path.open("a", encoding="utf-8") as fh:
            fh.write(entry)

        logger.debug("Appended note '%s' to %s", title, file_path)
