from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Message:
    """Unified representation of a captured note, regardless of its origin."""

    text: str
    source: str
    timestamp: datetime
    raw: dict = field(default_factory=dict)


@dataclass
class ClassifiedNote:
    """Structured result returned by any classifier implementation."""

    type: str
    title: str
    tags: list[str]
    summary: str
    content: str
