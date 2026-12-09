"""The checklist with its live counters (W-11)."""

from pydantic import BaseModel

from app.api.schemas.checklist_item_response import ChecklistItemResponse
from app.domain.checklist_item import ChecklistItem


class ChecklistResponse(BaseModel):
    """Items, collected and outstanding counts and the outstanding mandatory documents. Implements FR-2.5."""

    items: list[ChecklistItemResponse]
    collected_count: int
    outstanding_count: int
    missing_mandatory: list[str]

    @classmethod
    def of(cls, items: list[ChecklistItem]) -> "ChecklistResponse":
        """Count from the current items, so every tick-off returns updated counters."""
        collected = sum(item.is_collected for item in items)
        return cls(
            items=[ChecklistItemResponse.of(item) for item in items],
            collected_count=collected,
            outstanding_count=len(items) - collected,
            missing_mandatory=[item.document_name for item in items if item.is_mandatory and not item.is_collected],
        )
