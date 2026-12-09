"""Purposes of signed tokens (FR-13.2, FR-13.4, FR-13.6)."""

from enum import StrEnum


class TokenType(StrEnum):
    """A token is only accepted for the purpose it was issued for. Implements FR-13.2, FR-13.4, FR-13.6."""

    ACCESS = "access"
    INVITATION = "invitation"
    RESET = "reset"
