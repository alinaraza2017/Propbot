"""One page of the filtered audit log (W-41)."""

from pydantic import BaseModel

from app.api.schemas.audit_log_response import AuditLogResponse


class AuditLogPage(BaseModel):
    """Records of the page and the total number of matches. Implements FR-15.3."""

    items: list[AuditLogResponse]
    total: int
    offset: int
    limit: int
