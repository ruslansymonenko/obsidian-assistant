"""LoggerModule — lifecycle-managed, Rich-powered logging for the service registry.

Responsibilities
----------------
* Calls :func:`core.log_setup.setup_logging` during ``setup()`` so the rest of
  the app gets colourful Rich output from the very first log line.
* Installs a lightweight in-process ``_StatsHandler`` that counts every log
  record per level — useful for end-of-run summaries or future dashboards.
* Exposes :pyattr:`console` (the shared :class:`rich.console.Console` instance)
  so any module can render Rich output without importing ``core.log_setup``
  directly.
* On ``teardown()`` it prints a compact log-statistics panel so you can see at
  a glance whether any errors or warnings were raised during the run.

Planned extension points (see TODO markers below)
--------------------------------------------------
* File sink   — write a structured JSON log alongside the Rich terminal output.
* Error inbox — collect full ``LogRecord`` objects for WARNING+ so they can be
                surfaced in a summary or sent to an alerting channel.
* Metrics     — emit counters to Prometheus / OpenTelemetry.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import TYPE_CHECKING

from rich.panel import Panel
from rich.table import Table

from constants.app import LOG_LEVEL
from core.base_module import BaseModule
from core.log_setup import console, setup_logging

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Internal handler — collects per-level counters
# ---------------------------------------------------------------------------


class _StatsHandler(logging.Handler):
    """
    Lightweight handler that tallies records per level.

    It never emits output of its own — it only increments counters so that
    :pymeth:`LoggerModule.get_stats` can report them.

    Extension ideas
    ~~~~~~~~~~~~~~~
    * Store the last N ``LogRecord`` objects for WARNING+ (error inbox).
    * Write per-level counts to a metrics store on each ``emit()``.
    """

    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        # { level_name: count }  e.g. {"INFO": 42, "WARNING": 3}
        self._counts: dict[str, int] = defaultdict(int)

        # TODO: error inbox — uncomment to start collecting full records
        # self._error_records: list[logging.LogRecord] = []

    # ------------------------------------------------------------------
    # logging.Handler interface
    # ------------------------------------------------------------------

    def emit(self, record: logging.LogRecord) -> None:  # noqa: D102
        self._counts[record.levelname] += 1

        # TODO: error inbox
        # if record.levelno >= logging.WARNING:
        #     self._error_records.append(record)

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def get_stats(self) -> dict[str, int]:
        """Return a *copy* of the current level → count mapping."""
        return dict(self._counts)

    def reset(self) -> None:
        """Reset all counters (useful between test runs)."""
        self._counts.clear()


# ---------------------------------------------------------------------------
# Module
# ---------------------------------------------------------------------------


class LoggerModule(BaseModule):
    """
    Service-registry module that owns the application logging stack.

    Registered as ``"logger"``.  Has **no dependencies** and should therefore
    always be the first module listed in ``ACTIVE_MODULES``.

    Attributes
    ----------
    console:
        The shared :class:`rich.console.Console` instance configured with the
        application colour theme.  Other modules may inject this module and use
        ``logger_module.console`` for direct Rich output.

    Usage inside another module::

        from modules.logger.module import LoggerModule

        class MyModule(BaseModule):
            dependencies = ["logger"]

            async def setup(self, registry):
                log: LoggerModule = registry.resolve("logger")
                log.console.print("[highlight]Hello from MyModule![/highlight]")
    """

    name = "logger"
    dependencies: list[str] = []

    # Expose so other modules don't need to import core.log_setup
    console = console

    def __init__(self) -> None:
        self._stats_handler = _StatsHandler()
        self._level = LOG_LEVEL

    # ------------------------------------------------------------------
    # BaseModule lifecycle
    # ------------------------------------------------------------------

    async def setup(self, registry: "ServiceRegistry") -> None:  # noqa: ARG002
        """Initialise Rich logging and attach the stats handler."""
        setup_logging(level=self._level)

        # Attach the stats handler to the root logger so it sees every record
        # regardless of which child logger emitted it.
        root = logging.getLogger()
        root.addHandler(self._stats_handler)

        logger.debug("LoggerModule ready (level=%s)", logging.getLevelName(self._level))

        # TODO: file sink — add a JSON file handler here, e.g.:
        # from logging.handlers import RotatingFileHandler
        # import json_log_formatter
        # file_handler = RotatingFileHandler("logs/app.jsonl", maxBytes=10_000_000, backupCount=5)
        # file_handler.setFormatter(json_log_formatter.JSONFormatter())
        # root.addHandler(file_handler)

    async def teardown(self) -> None:
        """Print a log-statistics summary and detach the stats handler."""
        self._print_stats_panel()

        root = logging.getLogger()
        root.removeHandler(self._stats_handler)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_stats(self) -> dict[str, int]:
        """
        Return per-level log counts accumulated since ``setup()``.

        Example::

            stats = registry.resolve("logger").get_stats()
            # {"DEBUG": 5, "INFO": 42, "WARNING": 2}
        """
        return self._stats_handler.get_stats()

    def reset_stats(self) -> None:
        """Reset all counters (e.g. between processing batches)."""
        self._stats_handler.reset()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _print_stats_panel(self) -> None:
        """Render a Rich table with per-level counts inside a panel."""
        stats = self._stats_handler.get_stats()
        if not stats:
            return

        LEVEL_STYLES: dict[str, str] = {
            "DEBUG": "dim cyan",
            "INFO": "bold green",
            "WARNING": "bold yellow",
            "ERROR": "bold red",
            "CRITICAL": "bold white on red",
        }

        table = Table(
            show_header=True, header_style="bold white", box=None, padding=(0, 2)
        )
        table.add_column("Level", style="bold", min_width=10)
        table.add_column("Records", justify="right", min_width=8)

        # Print in severity order, then any unexpected levels alphabetically
        ordered = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        extra = sorted(k for k in stats if k not in ordered)

        for level in ordered + extra:
            count = stats.get(level, 0)
            if count == 0:
                continue
            style = LEVEL_STYLES.get(level, "white")
            table.add_row(f"[{style}]{level}[/{style}]", str(count))

        has_issues = bool(
            stats.get("ERROR") or stats.get("CRITICAL") or stats.get("WARNING")
        )
        border_style = (
            "red"
            if stats.get("ERROR") or stats.get("CRITICAL")
            else ("yellow" if stats.get("WARNING") else "green")
        )

        console.print(
            Panel(
                table,
                title="[bold white]Log Statistics[/bold white]",
                border_style=border_style,
                padding=(1, 2),
            )
        )

        if has_issues:
            logger.warning(
                "Run finished with warnings or errors — check the log above."
            )
