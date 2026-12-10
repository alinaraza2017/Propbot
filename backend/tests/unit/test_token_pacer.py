"""Pacing under a tokens-per-minute limit (REL-5, OPS-5, decision I79)."""

from app.ai.token_pacer import TokenPacer


class _FakeTime:
    def __init__(self) -> None:
        self.now = 0.0
        self.slept: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


def _pacer(limit: int) -> tuple[TokenPacer, _FakeTime]:
    fake = _FakeTime()
    return TokenPacer(limit, fake.clock, fake.sleep), fake


def test_call_waits_until_the_minute_has_room_rel_5() -> None:
    """REL-5: a call that would pass the limit waits for the oldest tokens to leave the window."""
    pacer, fake = _pacer(1000)
    pacer.wait_for(600)
    pacer.record(600)
    fake.now = 10.0
    pacer.wait_for(600)
    assert fake.slept == [50.0]


def test_calls_within_the_limit_and_oversized_first_calls_do_not_wait_rel_5() -> None:
    """REL-5: no waiting while there is room, and none for a single call above the limit."""
    pacer, fake = _pacer(1000)
    pacer.wait_for(5000)
    pacer.record(300)
    pacer.wait_for(600)
    assert fake.slept == []


def test_limit_zero_switches_pacing_off_ops_5() -> None:
    """OPS-5: the default of 0 never waits."""
    pacer, fake = _pacer(0)
    pacer.record(10**9)
    pacer.wait_for(10**9)
    assert fake.slept == []
