"""ConfigModule — loads application settings and exposes them via the registry."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import TYPE_CHECKING

from dotenv import load_dotenv

from constants.storage import DEFAULT_OUTPUT_PATH
from core.base_module import BaseModule

if TYPE_CHECKING:
    from core.registry import ServiceRegistry

load_dotenv()


def _require(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(
            f"Required environment variable '{key}' is missing. "
            "Copy .env.example to .env and fill in the values."
        )
    return value


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    gemini_api_key: str
    output_path: str


class ConfigModule(BaseModule):
    """
    Loads configuration from environment variables.

    Other modules retrieve settings via::

        cfg: ConfigModule = registry.resolve("config")
        settings = cfg.settings
    """

    name = "config"
    dependencies = []

    def __init__(self) -> None:
        self._settings: Settings | None = None

    @property
    def settings(self) -> Settings:
        if self._settings is None:
            raise RuntimeError("ConfigModule has not been set up yet.")
        return self._settings

    async def setup(self, registry: "ServiceRegistry") -> None:
        self._settings = Settings(
            telegram_bot_token=_require("TELEGRAM_BOT_TOKEN"),
            gemini_api_key=_require("GEMINI_API_KEY"),
            output_path=(
                os.getenv("OUTPUT_PATH")
                or os.getenv("VAULT_PATH", DEFAULT_OUTPUT_PATH)
            ),
        )
