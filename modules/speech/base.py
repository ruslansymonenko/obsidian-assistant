"""AbstractSpeech — interface every speech-to-text module must satisfy."""

from abc import abstractmethod

from core.base_module import BaseModule


class AbstractSpeech(BaseModule):
    """
    Shared interface for all speech-to-text backends.

    Concrete implementations (e.g. FasterWhisperSpeechModule) inherit from this
    and are registered under the name ``"speech"``.
    """

    @abstractmethod
    async def transcribe(self, audio_path: str) -> str:
        """
        Transcribe the audio file at *audio_path* and return the transcript text.

        The implementation is responsible for running any blocking I/O or CPU work
        off the event loop (e.g. via ``run_in_executor``).
        """
