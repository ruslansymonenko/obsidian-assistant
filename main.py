import logging

from ai.classifier import Classifier
from config import load_settings
from constants.app import LOG_FORMAT, LOG_LEVEL
from core.note_writer import NoteWriter
from core.processor import Processor
from sources.telegram_source import TelegramSource

logging.basicConfig(level=LOG_LEVEL, format=LOG_FORMAT)


def main() -> None:
    settings = load_settings()

    classifier = Classifier(api_key=settings.gemini_api_key)
    note_writer = NoteWriter(output_path=settings.output_path)
    processor = Processor(classifier=classifier, note_writer=note_writer)

    source = TelegramSource(
        token=settings.telegram_bot_token,
        processor=processor.process,
    )
    source.start()


if __name__ == "__main__":
    main()
