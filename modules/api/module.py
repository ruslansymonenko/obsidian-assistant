"""FastAPIModule — serves an HTTP API alongside the Telegram bot."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING

import uvicorn
from fastapi import FastAPI, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse

from constants.app import APP_NAME, LOG_FILE
from core.base_module import BaseModule

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

logger = logging.getLogger(__name__)

_HOST = "0.0.0.0"
_PORT = 8000


# ---------------------------------------------------------------------------
# Log viewer helpers
# ---------------------------------------------------------------------------

_LEVEL_BADGE: dict[str, tuple[str, str]] = {
    "DEBUG": ("#6c757d", "#fff"),
    "INFO": ("#0d6efd", "#fff"),
    "WARNING": ("#ffc107", "#212529"),
    "ERROR": ("#dc3545", "#fff"),
    "CRITICAL": ("#6f42c1", "#fff"),
}


# Load HTML template from file (placeholders use {KEY} notation, replaced via .replace()).
def _load_page_template() -> str:
    """Load the HTML template from logs_page.html."""
    template_path = Path(__file__).parent / "logs_page.html"
    return template_path.read_text(encoding="utf-8")


_PAGE_TEMPLATE = _load_page_template()


def _esc(text: str) -> str:
    """Minimal HTML escaping for attribute values and text content."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _build_rows(records: list[dict]) -> str:
    if not records:
        return '<tr><td colspan="4" class="empty-cell">No log records found.</td></tr>'

    parts: list[str] = []
    for r in records:
        ts = _esc(r.get("ts", ""))
        lvl = r.get("level", "UNKNOWN")
        lname = _esc(r.get("logger", ""))
        msg = _esc(r.get("msg", ""))
        bg, fg = _LEVEL_BADGE.get(lvl, ("#6c757d", "#fff"))
        # data-msg / data-lgr carry lowercased text for case-insensitive live
        # search in JS.  HTML entities are decoded by the browser before JS
        # reads dataset.*, so user searches against the real text correctly.
        parts.append(
            f'<tr class="log-row" data-msg="{msg.lower()}" data-lgr="{lname.lower()}">'
            f'<td class="ts">{ts}</td>'
            f'<td><span class="badge" style="background:{bg};color:{fg}">{lvl}</span></td>'
            f'<td class="lgr" title="{lname}">{lname}</td>'
            f'<td class="msg">{msg}</td>'
            f"</tr>"
        )
    return "\n        ".join(parts)


def _level_options(selected: str) -> str:
    pairs = [
        ("", "All levels"),
        ("DEBUG", "DEBUG"),
        ("INFO", "INFO"),
        ("WARNING", "WARNING"),
        ("ERROR", "ERROR"),
        ("CRITICAL", "CRITICAL"),
    ]
    opts: list[str] = []
    for val, label in pairs:
        sel = " selected" if val == selected else ""
        opts.append(f'<option value="{val}"{sel}>{label}</option>')
    return "".join(opts)


def _render_page(records: list[dict], level: str, limit: int, search: str) -> str:
    return (
        _PAGE_TEMPLATE.replace("{APP_NAME}", APP_NAME)
        .replace("{TOTAL_COUNT}", str(len(records)))
        .replace("{LEVEL_OPTIONS}", _level_options(level))
        .replace("{LIMIT}", str(limit))
        .replace("{SEARCH}", _esc(search))
        .replace("{ROWS}", _build_rows(records))
    )


def _read_records(
    log_file: Path,
    level_filter: str,
    limit: int,
    search: str,
) -> list[dict]:
    """Parse *log_file* (JSON Lines), apply filters, return newest-first."""
    if not log_file.exists():
        return []

    records: list[dict] = []
    try:
        with log_file.open(encoding="utf-8") as fh:
            for raw in fh:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    record = json.loads(raw)
                except json.JSONDecodeError:
                    continue  # skip malformed lines gracefully

                if level_filter and record.get("level") != level_filter:
                    continue
                if search and search.lower() not in record.get("msg", "").lower():
                    continue

                records.append(record)
    except OSError:
        return []

    records.reverse()  # newest first
    return records[:limit]


# ---------------------------------------------------------------------------
# Module
# ---------------------------------------------------------------------------


class FastAPIModule(BaseModule):
    """
    Runs a FastAPI HTTP server as a module inside the shared asyncio event loop.

    Registered as ``"api"``.
    Depends on ``"logger"`` to ensure the logging stack is ready before the
    global exception handler tries to emit records.

    Uvicorn is started programmatically with ``loop="none"`` so it attaches to
    the already-running event loop instead of creating its own.
    """

    name = "api"
    dependencies: list[str] = ["logger"]

    def __init__(self) -> None:
        self._server: uvicorn.Server | None = None

    async def setup(self, registry: "ServiceRegistry") -> None:
        app = FastAPI(title=APP_NAME)

        # ------------------------------------------------------------------
        # Feature 2: global unhandled-exception handler
        # ------------------------------------------------------------------

        @app.exception_handler(Exception)
        async def _global_exception_handler(
            request: Request, exc: Exception
        ) -> JSONResponse:
            """Catch every unhandled exception, log the full traceback, and
            return a generic 500 JSON response so the server never crashes."""
            logger.exception(
                "Unhandled exception on %s %s", request.method, request.url.path
            )
            return JSONResponse(
                status_code=500,
                content={"error": "Internal server error — see logs for details."},
            )

        # ------------------------------------------------------------------
        # Health check
        # ------------------------------------------------------------------

        @app.get("/health")
        async def health() -> dict:
            return {"status": "ok", "service": APP_NAME}

        # ------------------------------------------------------------------
        # Feature 3: log viewer endpoint
        # ------------------------------------------------------------------

        @app.get("/logs", response_class=HTMLResponse)
        async def view_logs(
            level: str = Query(
                default="",
                description="Filter by log level (DEBUG/INFO/WARNING/ERROR/CRITICAL)",
            ),
            limit: int = Query(
                default=200,
                ge=1,
                le=50_000,
                description="Maximum number of records to return",
            ),
            search: str = Query(
                default="",
                description="Substring match on the message field",
            ),
        ) -> HTMLResponse:
            """Return an HTML page with the most recent application logs.

            Reads ``logs/app.jsonl`` written by LoggerModule.  Returns an
            empty-state page when the file does not exist yet.  Filtering is
            done server-side; the page also offers live client-side search via
            vanilla JavaScript.
            """
            level_upper = level.upper() if level else ""
            records = _read_records(
                log_file=LOG_FILE,
                level_filter=level_upper,
                limit=limit,
                search=search,
            )
            return HTMLResponse(
                content=_render_page(records, level_upper, limit, search)
            )

        config = uvicorn.Config(
            app=app,
            host=_HOST,
            port=_PORT,
            loop="none",  # do NOT let uvicorn create or manage the event loop
            log_config=None,  # let the application's logging config handle formatting
        )
        self._server = uvicorn.Server(config=config)
        logger.info("FastAPI module configured on %s:%s", _HOST, _PORT)

    async def run(self) -> None:
        """Serve HTTP requests until cancelled."""
        assert self._server is not None, "FastAPIModule not set up"
        logger.info("FastAPI server starting on http://%s:%s", _HOST, _PORT)
        await self._server.serve()

    async def teardown(self) -> None:
        """Signal uvicorn to stop accepting new connections and exit cleanly."""
        if self._server is not None:
            self._server.should_exit = True
            logger.info("FastAPI server stopping.")
