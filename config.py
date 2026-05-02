import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _require(key: str) -> str:
    """Return the value of a required env variable or raise a clear error."""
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
    vault_path: str


def load_settings() -> Settings:
    return Settings(
        telegram_bot_token=_require("TELEGRAM_BOT_TOKEN"),
        gemini_api_key=_require("GEMINI_API_KEY"),
        vault_path=os.getenv("VAULT_PATH", "./vault"),
    )
