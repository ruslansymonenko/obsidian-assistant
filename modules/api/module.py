"""FastAPIModule — serves an HTTP API alongside the Telegram bot."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import uvicorn
from fastapi import FastAPI

from core.base_module import BaseModule
from constants.app import APP_NAME

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

logger = logging.getLogger(__name__)

_HOST = "0.0.0.0"
_PORT = 8000


class FastAPIModule(BaseModule):
    """
    Runs a FastAPI HTTP server as a module inside the shared asyncio event loop.

    Registered as ``"api"``.
    No dependencies on other modules — intentionally standalone at this stage.

    Uvicorn is started programmatically with ``loop="none"`` so it attaches to
    the already-running event loop instead of creating its own.
    """

    name = "api"
    dependencies: list[str] = []

    def __init__(self) -> None:
        self._server: uvicorn.Server | None = None

    async def setup(self, registry: "ServiceRegistry") -> None:
        app = FastAPI(title=APP_NAME)

        @app.get("/health")
        async def health() -> dict:
            return {"status": "ok", "service": APP_NAME}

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
