"""An entity found in a section (W-06)."""

from pydantic import BaseModel, ConfigDict


class ExtractedEntityResponse(BaseModel):
    """Entity type, value and equipment quantity. Implements FR-1.4."""

    model_config = ConfigDict(from_attributes=True)

    entity_type: str
    value: str
    quantity: int | None
