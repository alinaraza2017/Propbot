"""OPS-2, REL-1: the Docker health probe never stops an API that is still starting."""

from pathlib import Path

from app.infrastructure.container_healthcheck import ContainerHealthcheck


def _check(answers: list[bool], marker: Path) -> tuple[list[int], list[str]]:
    stops: list[str] = []
    results = iter(answers)
    healthcheck = ContainerHealthcheck(lambda: next(results), lambda: stops.append("stop"), marker)
    return [healthcheck.run() for _ in answers], stops


def test_ops2_starting_api_is_not_stopped(tmp_path: Path) -> None:
    """OPS-2: failed probes before the first answer report unhealthy and stop nothing."""
    assert _check([False, False, True], tmp_path / "answered") == ([1, 1, 0], [])


def test_rel1_api_that_stops_answering_is_stopped_once(tmp_path: Path) -> None:
    """REL-1: after a first answer a failed probe stops the API; the restarted one starts clean."""
    assert _check([True, False, False], tmp_path / "answered") == ([0, 1, 1], ["stop"])
