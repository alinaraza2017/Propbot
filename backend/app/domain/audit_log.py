"""AuditLog entity (Figure 3.22, Table 3.12)."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.audit_action import AuditAction
from app.domain.base import Base


class AuditLog(Base):
    """An insert-only record of a significant action.

    User and project are copied, not referenced, so the record stays valid
    when the referenced rows change (FR-15.2). The table grants no UPDATE or
    DELETE to the application role (FR-15.4). Implements FR-15.1, FR-15.2, FR-15.4.
    """

    __tablename__ = "audit_logs"

    log_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_name: Mapped[str] = mapped_column(String(120), nullable=False)
    action_type: Mapped[str] = mapped_column(String(40), nullable=False)
    project_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    project_name: Mapped[str | None] = mapped_column(String(200))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    details_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    @classmethod
    def record(
        cls,
        org_id: uuid.UUID,
        user_id: uuid.UUID,
        user_name: str,
        action: AuditAction,
        project: tuple[uuid.UUID, str] | None,
        details: dict[str, Any],
    ) -> "AuditLog":
        """Build the audit record of one action (`project` is its id and name, if any). Implements FR-15.1."""
        project_id, project_name = project if project else (None, None)
        return cls(
            org_id=org_id,
            user_id=user_id,
            user_name=user_name,
            action_type=action.value,
            project_id=project_id,
            project_name=project_name,
            details_json=details,
        )
