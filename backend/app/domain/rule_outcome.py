"""Result of a rule-based evaluation (FR-3.3)."""

from dataclasses import dataclass

from app.domain.rating import Rating


@dataclass(frozen=True)
class RuleOutcome:
    """Rating with the short reason and the evidence reference of one comparison.

    Implements FR-3.3, FR-3.10.
    """

    rating: Rating
    reason: str
    evidence: str | None
