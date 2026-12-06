"""Verified content of a signed token."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from app.security.token_type import TokenType


@dataclass(frozen=True)
class TokenClaims:
    """Subject, purpose, token version, password fingerprint and expiry of a verified token.

    Implements FR-13.4 (token version), FR-13.6 (single-use reset link).
    """

    user_id: uuid.UUID
    token_type: TokenType
    token_version: int
    password_fingerprint: str | None
    expires_at: datetime
