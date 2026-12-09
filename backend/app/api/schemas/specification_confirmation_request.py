"""Body of the parameter confirmation (W-13)."""

from pydantic import BaseModel


class SpecificationConfirmationRequest(BaseModel):
    """Keys of the parameters to confirm; null confirms all ("Confirm all"). Implements FR-3.2."""

    parameter_keys: list[str] | None = None
