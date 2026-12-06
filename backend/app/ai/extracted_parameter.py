"""A specification parameter read from a datasheet (D10)."""

from dataclasses import dataclass
from typing import Any

CONFIDENT = "confident"
NEEDS_REVIEW = "needs_review"


@dataclass(frozen=True)
class ExtractedParameter:
    """Label, value, unit and page of one datasheet parameter, and whether it was read confidently.

    Implements FR-3.2.
    """

    label: str
    value: float | str
    unit: str | None
    page: int
    is_confident: bool
    is_optional: bool

    def to_entry(self) -> dict[str, Any]:
        """The stored form of the parameter; it starts unconfirmed (FR-3.2)."""
        return {
            "label": self.label,
            "value": self.value,
            "unit": self.unit,
            "page": self.page,
            "confidence": CONFIDENT if self.is_confident else NEEDS_REVIEW,
            "is_confirmed": False,
            "is_optional": self.is_optional,
        }
