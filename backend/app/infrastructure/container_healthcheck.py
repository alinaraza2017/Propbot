"""Container health probe that restarts an API which stopped answering (OPS-2, REL-1)."""

from collections.abc import Callable
from pathlib import Path


class ContainerHealthcheck:
    """Runs one health probe for Docker.

    An API that has answered before and fails now is stopped, so that the restart
    policy brings it back. An API that is still starting is only reported as not
    healthy: stopping it would restart it forever. Implements OPS-2, REL-1.
    """

    def __init__(self, probe: Callable[[], bool], stop_api: Callable[[], None], answered_marker: Path) -> None:
        """Keep the probe, the way to stop the API and the file that records a first answer."""
        self._probe = probe
        self._stop_api = stop_api
        self._answered_marker = answered_marker

    def run(self) -> int:
        """Return the exit code Docker expects: 0 healthy, 1 not healthy."""
        if self._probe():
            self._answered_marker.touch()
            return 0
        if self._answered_marker.exists():
            self._answered_marker.unlink()
            self._stop_api()
        return 1
