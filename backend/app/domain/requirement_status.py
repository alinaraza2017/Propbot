"""Registry decisions of a requirement (Figure 3.50)."""

from enum import StrEnum


class RequirementStatus(StrEnum):
    """Requirement registry states. Implements FR-1.10 (Figure 3.50)."""

    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    MERGED = "merged"
    REJECTED = "rejected"
