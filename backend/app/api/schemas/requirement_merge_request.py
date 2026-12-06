"""Body of "Merge selected" (W-09)."""

import uuid

from pydantic import BaseModel, Field


class RequirementMergeRequest(BaseModel):
    """The selected requirements; all are merged into the one with the lowest ID. Implements FR-1.10."""

    requirement_ids: list[uuid.UUID] = Field(min_length=2)
