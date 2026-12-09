"""A requirement sentence found in a section (FR-1.10)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class FoundRequirement:
    """Position of the source section and the requirement sentence. Implements FR-1.10."""

    section_position: int
    text: str
