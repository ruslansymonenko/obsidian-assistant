"""Logging configuration using the Rich library for styled, colourful output."""

from __future__ import annotations

import logging

from rich.console import Console
from rich.logging import RichHandler
from rich.theme import Theme

# ---------------------------------------------------------------------------
# Shared console instance (used for logging AND direct Rich output in main.py)
# ---------------------------------------------------------------------------

CONSOLE_THEME = Theme(
    {
        "logging.level.debug": "dim cyan",
        "logging.level.info": "bold green",
        "logging.level.warning": "bold yellow",
        "logging.level.error": "bold red",
        "logging.level.critical": "bold white on red",
        # application-specific markup tags you can use in log messages
        "module": "bold magenta",
        "event": "bold cyan",
        "highlight": "bold yellow",
    }
)

console = Console(theme=CONSOLE_THEME)


# ---------------------------------------------------------------------------
# Public setup function
# ---------------------------------------------------------------------------


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure the root logger to use :class:`rich.logging.RichHandler`.

    Call this **once** at application startup, before any other loggers are used.

    Args:
        level: Minimum log level (e.g. ``logging.DEBUG``).  Defaults to INFO.
    """
    rich_handler = RichHandler(
        level=level,
        console=console,
        show_time=True,
        show_level=True,
        show_path=True,
        markup=True,  # allows [bold]...[/bold] inside log messages
        rich_tracebacks=True,  # pretty-prints exceptions with syntax highlight
        tracebacks_show_locals=True,
        log_time_format="[%H:%M:%S]",
    )

    logging.basicConfig(
        level=level,
        format="%(message)s",  # Rich handler renders the full line itself
        datefmt="[%X]",
        handlers=[rich_handler],
        force=True,  # override any prior basicConfig calls
    )

    # Silence overly verbose third-party loggers
    _quiet = [
        "httpx",
        "httpcore",
        "telegram",
        "telegram.ext",
        "google.api_core",
        "google.auth",
        "urllib3",
        "asyncio",
    ]
    for name in _quiet:
        logging.getLogger(name).setLevel(logging.WARNING)
