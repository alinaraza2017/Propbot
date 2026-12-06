"""User entity (Figure 3.22, Table 3.8)."""

import uuid
from datetime import datetime, timedelta

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, SmallInteger, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.errors import ConflictError
from app.domain.base import Base
from app.domain.enum_column import EnumColumn
from app.domain.permission import Permission
from app.domain.role import Role
from app.domain.role_permissions import ROLE_PERMISSIONS


class User(Base):
    """A person with one of five roles, its credentials, session version and lockout state.

    Implements FR-13.1, FR-13.2, FR-13.4, FR-13.5, FR-13.6, SEC-7 (Figure 3.47).
    """

    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organisations.org_id"))
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(EnumColumn.of(Role, "role_enum"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    failed_logins: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, server_default="0")
    first_failed_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @classmethod
    def invite(cls, email: str, name: str, role: Role, org_id: uuid.UUID | None) -> "User":
        """Create a pending user without a password (Pending Activation state). Implements FR-13.2."""
        return cls(
            user_id=uuid.uuid4(),
            email=email.lower(),
            name=name,
            role=role,
            org_id=org_id,
            is_active=False,
            token_version=0,
            failed_logins=0,
        )

    @property
    def is_pending(self) -> bool:
        """True while the invitation has not been accepted."""
        return self.password_hash is None

    @property
    def is_deactivated(self) -> bool:
        """True after an activated account was switched off; this is final (FR-13.5, Figure 3.47)."""
        return not self.is_active and self.password_hash is not None

    def renew_invitation(self) -> None:
        """Invalidate earlier invitation links before a resend (FR-13.2)."""
        if not self.is_pending:
            raise ConflictError("Only a pending invitation can be resent.")
        self.token_version += 1

    def activate(self, password_hash: str) -> None:
        """Set the first password and move the account to Active. Implements FR-13.2."""
        if not self.is_pending:
            raise ConflictError("This invitation has already been used.")
        self.password_hash = password_hash
        self.is_active = True

    def is_locked(self, now: datetime) -> bool:
        """True while a 15-minute lock is running. Implements SEC-7."""
        return self.locked_until is not None and self.locked_until > now

    def register_failed_login(self, now: datetime, window: timedelta, max_failures: int, lock: timedelta) -> bool:
        """Count a failed sign-in in the current window; return True when this failure locks the account.

        Implements SEC-7.
        """
        window_expired = self.first_failed_login_at is None or now - self.first_failed_login_at > window
        if window_expired:
            self.first_failed_login_at = now
            self.failed_logins = 0
        self.failed_logins += 1
        if self.failed_logins < max_failures:
            return False
        self.locked_until = now + lock
        self.failed_logins = 0
        self.first_failed_login_at = None
        return True

    def register_successful_login(self) -> None:
        """Clear the failure window after a successful sign-in. Implements SEC-7."""
        self.failed_logins = 0
        self.first_failed_login_at = None
        self.locked_until = None

    def reset_password(self, password_hash: str) -> None:
        """Replace the password of an active account. Implements FR-13.6."""
        if not self.is_active:
            raise ConflictError("The account is not active.")
        self.password_hash = password_hash
        self.register_successful_login()

    def deactivate(self) -> None:
        """Set is_active false and increment token_version so every token is rejected. Implements FR-13.5."""
        if not self.is_active:
            raise ConflictError("The account is not active.")
        self.is_active = False
        self.token_version += 1

    def accepts_token_version(self, token_version: int) -> bool:
        """True when a token of `token_version` is still valid for this user. Implements FR-13.4."""
        return self.is_active and token_version == self.token_version

    def has_permission(self, permission: Permission) -> bool:
        """True when this user's role grants `permission`. Implements FR-13.1, SEC-1."""
        return permission in ROLE_PERMISSIONS[self.role]
