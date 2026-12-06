"""Body of a requirement edit (W-09)."""

from pydantic import BaseModel, Field


class RequirementTextRequest(BaseModel):
    """The corrected requirement text. Implements FR-1.10."""

    text: str = Field(min_length=1, max_length=4000)
