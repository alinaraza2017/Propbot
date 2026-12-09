"""Monthly token budget rules (OPS-3)."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from app.domain.token_budget import TokenBudget

BUDGET = TokenBudget(1000, 0.8, ZoneInfo("Asia/Karachi"))


def test_budget_is_exhausted_at_one_hundred_percent_ops_3():
    """OPS-3: new AI requests are refused once 100 % of the budget is used."""
    assert not BUDGET.is_exhausted(999)
    assert BUDGET.is_exhausted(1000)
    assert BUDGET.is_exhausted(1500)


def test_warning_fires_only_when_eighty_percent_is_first_reached_ops_3():
    """OPS-3: the Org Admin email is sent once, by the call that reaches 80 %."""
    assert BUDGET.crosses_warning(700, 800)
    assert BUDGET.crosses_warning(799, 1200)
    assert not BUDGET.crosses_warning(500, 799)
    assert not BUDGET.crosses_warning(800, 900)


def test_month_starts_in_the_local_time_zone_ops_3():
    """OPS-3: the monthly period follows the local calendar (UTC 31 Jan 20:00 is already 1 Feb in Karachi)."""
    start = BUDGET.period_start(datetime(2026, 1, 31, 20, 0, tzinfo=UTC))
    assert (start.year, start.month, start.day, start.hour) == (2026, 2, 1, 0)
    assert start.utcoffset() is not None
