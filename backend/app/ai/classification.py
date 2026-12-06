"""Result of classifying one section (FR-1.3)."""

from dataclasses import dataclass

from app.domain.section_category import SectionCategory


@dataclass(frozen=True)
class Classification:
    """The winning category and its score (0–1). Implements FR-1.3."""

    category: SectionCategory
    confidence: float
