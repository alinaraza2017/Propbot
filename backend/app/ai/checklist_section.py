"""The part of an RFP section the checklist extractor reads (FR-2.1)."""

from dataclasses import dataclass

from app.domain.section_category import SectionCategory


@dataclass(frozen=True)
class ChecklistSection:
    """Position, heading, text and (possibly re-labelled) category of a section. Implements FR-2.1, FR-2.3."""

    position: int
    heading: str
    text: str
    category: SectionCategory
