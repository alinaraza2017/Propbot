"""Body of "Edit value" (W-13)."""

from pydantic import BaseModel, Field


class ParameterValueRequest(BaseModel):
    """Corrected value and optional unit of a datasheet parameter. Implements FR-3.2."""

    value: str = Field(min_length=1, max_length=120)
    unit: str | None = Field(default=None, max_length=20)
