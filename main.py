import logging

from ai.classifier import Classifier
from config import load_settings
from core.processor import Processor
from core.vault_writer import VaultWriter
from sources.telegram_source import TelegramSource

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def main() -> None:
    settings = load_settings()

    classifier = Classifier(api_key=settings.gemini_api_key)
    vault_writer = VaultWriter(vault_path=settings.vault_path)
    processor = Processor(classifier=classifier, vault_writer=vault_writer)

    source = TelegramSource(
        token=settings.telegram_bot_token,
        processor=processor.process,
    )
    source.start()


if __name__ == "__main__":
    main()
