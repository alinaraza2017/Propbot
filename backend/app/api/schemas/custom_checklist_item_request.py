"""Body of "Add Custom Item" (W-12)."""

from pydantic import BaseModel, Field

from app.domain.team import Team


class CustomChecklistItemRequest(BaseModel):
    """Name, type, team and optional RFP reference of a custom item. Implements FR-2.7."""

    document_name: str = Field(min_length=1, max_length=255)
    is_mandatory: bool
    responsible_team: Team
    rfp_reference: str | None = Field(default=None, max_length=500)
