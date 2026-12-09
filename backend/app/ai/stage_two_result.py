"""Output of the second parsing stage (FR-1.7)."""

from dataclasses import dataclass

from app.ai.closing_date_candidate import ClosingDateCandidate
from app.ai.found_entity import FoundEntity
from app.ai.found_requirement import FoundRequirement


@dataclass(frozen=True)
class StageTwoResult:
    """Entities per section position, delivery scope, requirements and closing-date candidates.

    Implements FR-1.4, FR-1.5, FR-1.9, FR-1.10.
    """

    entities: dict[int, list[FoundEntity]]
    delivery_scope: list[str]
    requirements: list[FoundRequirement]
    closing_dates: list[ClosingDateCandidate]
