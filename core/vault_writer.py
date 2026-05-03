"""
Backward-compatibility shim.

VaultWriter is kept so that any external code referencing the old name
continues to work. New code should import NoteWriter from core.note_writer.
"""

from core.note_writer import NoteWriter as VaultWriter  # noqa: F401

__all__ = ["VaultWriter"]
