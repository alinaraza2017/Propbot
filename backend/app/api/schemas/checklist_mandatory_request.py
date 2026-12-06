"""Body of the mandatory/optional change (W-11)."""

from pydantic import BaseModel


class ChecklistMandatoryRequest(BaseModel):
    """True for mandatory, false for optional. Implements FR-2.2."""

    is_mandatory: bool
