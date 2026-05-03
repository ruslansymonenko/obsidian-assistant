"""
app_config.py — single configuration point for active module implementations.

To swap a module for a different implementation:
  1. Import the new concrete class.
  2. Replace the relevant entry in ACTIVE_MODULES.
  3. No other file needs to change.
"""

from modules.api.module import FastAPIModule
from modules.classifier.gemini.module import GeminiClassifierModule
from modules.config.module import ConfigModule
from modules.event_bus.module import EventBusModule
from modules.logger.module import LoggerModule
from modules.processor.module import ProcessorModule
from modules.source.telegram.module import TelegramSourceModule
from modules.speech.faster_whisper.module import FasterWhisperSpeechModule
from modules.storage.markdown.module import MarkdownStorageModule

ACTIVE_MODULES = [
    LoggerModule(),
    ConfigModule(),
    EventBusModule(),
    GeminiClassifierModule(),
    MarkdownStorageModule(),
    ProcessorModule(),
    FasterWhisperSpeechModule(),
    TelegramSourceModule(),
    FastAPIModule(),
]
