"""Monthly OpenAI token budget of an organisation (OPS-3)."""

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class TokenBudget:
    """The configured monthly token limit and its warning level. Implements OPS-3, OPS-5.

    A month is the calendar month in the platform's local time zone.
    """

    monthly_tokens: int
    warning_ratio: float
    time_zone: ZoneInfo

    def period_start(self, now: datetime) -> datetime:
        """Start of the calendar month that contains `now`, in the local time zone."""
        return now.astimezone(self.time_zone).replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    def is_exhausted(self, used_tokens: int) -> bool:
        """True when the month's usage has reached 100 % of the budget, so new AI requests are refused."""
        return used_tokens >= self.monthly_tokens

    def crosses_warning(self, used_before: int, used_after: int) -> bool:
        """True when a call moved the usage from below to at or above the warning level (80 % by default)."""
        warning_level = self.monthly_tokens * self.warning_ratio
        return used_before < warning_level <= used_after
