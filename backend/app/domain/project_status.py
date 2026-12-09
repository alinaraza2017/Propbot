"""Project status values (FR-9.6)."""

from enum import StrEnum


class ProjectStatus(StrEnum):
    """The four project states of Figure 3.48. Implements FR-9.6."""

    ACTIVE = "active"
    SUBMITTED = "submitted"
    WON = "won"
    LOST = "lost"
