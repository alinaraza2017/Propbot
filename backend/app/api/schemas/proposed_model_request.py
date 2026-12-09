"""Body of "Add model" (W-14 Compliance Inputs)."""

from pydantic import BaseModel, Field


class ProposedModelRequest(BaseModel):
    """OEM vendor, model number and equipment category of a proposed model. Implements FR-3.1."""

    vendor: str = Field(min_length=1, max_length=120)
    model_number: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=120)
