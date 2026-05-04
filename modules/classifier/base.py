"""AbstractClassifier — interface that every classifier implementation must satisfy."""

from abc import ABC, abstractmethod

from core.base_module import BaseModule
from core.models import ClassifiedNote


class ClassifierUnavailableError(Exception):
    """
    Raised when no classifier backend can produce a response
    (e.g. all Gemini models returned 503 or a network error occurred).

    The processor catches this to save a draft note and re-raises it so the
    transport layer (e.g. Telegram) can notify the user.
    """


class AbstractClassifier(BaseModule, ABC):
    """
    Shared interface for all classifier backends.

    Concrete implementations (e.g. GeminiClassifierModule) inherit from this
    and are registered under the name ``"classifier"``.  The rest of the system
    depends only on this interface.
    """

    @abstractmethod
    async def classify(self, text: str) -> ClassifiedNote:
        """Classify *text* and return a structured ClassifiedNote."""
