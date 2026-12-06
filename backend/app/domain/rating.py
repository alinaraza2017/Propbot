"""Compliance ratings (FR-3.3)."""

from enum import StrEnum


class Rating(StrEnum):
    """Fully, Partially or Non-Compliant. Implements FR-3.3, FR-3.5."""

    FC = "FC"
    PC = "PC"
    NC = "NC"
