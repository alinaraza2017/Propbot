"""OPS-2, REL-1: the Docker health probe stops only an API that keeps failing."""

from pathlib import Path

from app.infrastructure.container_healthcheck import ContainerHealthcheck


def _check(answers: list[bool], counter: Path) -> tuple[list[int], int]:
    stops: list[str] = []
    results = iter(answers)
    healthcheck = ContainerHealthcheck(lambda: next(results), lambda: stops.append("stop"), counter, 3)
    return [healthcheck.run() for _ in answers], len(stops)


def test_ops2_starting_api_is_never_stopped(tmp_path: Path) -> None:
    """OPS-2: failed probes before the first answer report unhealthy and stop nothing."""
    assert _check([False] * 5 + [True], tmp_path / "failures") == ([1, 1, 1, 1, 1, 0], 0)


def test_rel1_api_is_stopped_once_after_repeated_failures(tmp_path: Path) -> None:
    """REL-1: the limit of failures in a row stops the API; the restarted one starts clean."""
    assert _check([True, False, False, False, False], tmp_path / "failures") == ([0, 1, 1, 1, 1], 1)


def test_rel1_a_slow_answer_during_parsing_does_not_stop_the_api(tmp_path: Path) -> None:
    """REL-1, PER-1: failures below the limit are forgotten after the next answer."""
    assert _check([True, False, False, True, False, False], tmp_path / "failures") == ([0, 1, 1, 0, 1, 1], 0)
