"""Body of "Save Override" (W-15)."""

from pydantic import BaseModel, Field

from app.domain.rating import Rating


class ComplianceOverrideRequest(BaseModel):
    """New rating and the mandatory justification note. Implements FR-3.6."""

    rating: Rating
    justification: str = Field(min_length=1, max_length=2000)
