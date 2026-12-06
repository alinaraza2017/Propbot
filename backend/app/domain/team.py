"""Responsible teams of checklist items (FR-2.3)."""

from enum import StrEnum


class Team(StrEnum):
    """Team responsible for collecting a submission document. Implements FR-2.3."""

    PRESALES = "presales"
    SALES = "sales"
    FINANCE = "finance"
