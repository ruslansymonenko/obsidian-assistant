from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Message:
    """Unified representation of a captured note, regardless of its origin."""

    text: str
    source: str
    timestamp: datetime
    raw: dict = field(default_factory=dict)
