"""The five fixed RFP section categories (FR-1.3)."""

from enum import StrEnum


class SectionCategory(StrEnum):
    """Exactly five fixed classification categories. Implements FR-1.3."""

    TECHNICAL = "technical"
    COMMERCIAL = "commercial"
    FINANCIAL = "financial"
    LEGAL = "legal"
    PRESALES = "presales"
