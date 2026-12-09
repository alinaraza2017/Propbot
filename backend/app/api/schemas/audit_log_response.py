"""One audit record (W-41, W-42)."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    """The FR-15.2 fields of an audit record. Implements FR-15.2."""

    model_config = ConfigDict(from_attributes=True)

    log_id: int
    timestamp: datetime
    user_id: uuid.UUID
    user_name: str
    action_type: str
    project_id: uuid.UUID | None
    project_name: str | None
    details_json: dict[str, Any]
