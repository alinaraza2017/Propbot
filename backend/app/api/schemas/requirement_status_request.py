"""Body of the accept/reject decision (W-09)."""

from pydantic import BaseModel

from app.domain.requirement_status import RequirementStatus


class RequirementStatusRequest(BaseModel):
    """`accepted` or `rejected`. Implements FR-1.10."""

    status: RequirementStatus
