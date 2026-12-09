"""Source of the current time (injected so that time rules can be tested)."""

from datetime import UTC, datetime


class Clock:
    """Returns timezone-aware UTC timestamps. Used by expiry and lockout rules (FR-13.2, FR-13.6, SEC-7)."""

    def now(self) -> datetime:
        """Current time in UTC."""
        return datetime.now(UTC)
