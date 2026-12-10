"""Container health probe that restarts an API which stopped answering (OPS-2, REL-1)."""

from collections.abc import Callable
from pathlib import Path


class ContainerHealthcheck:
    """Runs one health probe for Docker.

    An API that has answered before is stopped only after `failures_before_restart`
    failed probes in a row, so that one slow answer during a CPU-bound parse does not
    take the service down. An API that is still starting is only reported as not
    healthy: stopping it would restart it forever. Implements OPS-2, REL-1.
    """

    def __init__(
        self,
        probe: Callable[[], bool],
        stop_api: Callable[[], None],
        failure_file: Path,
        failures_before_restart: int,
    ) -> None:
        """Keep the probe, the way to stop the API, the failure counter file and the limit."""
        self._probe = probe
        self._stop_api = stop_api
        self._failure_file = failure_file
        self._failures_before_restart = failures_before_restart

    def run(self) -> int:
        """Return the exit code Docker expects: 0 healthy, 1 not healthy."""
        if self._probe():
            self._failure_file.write_text("0")
            return 0
        # The file exists only after a first answer.
        if self._failure_file.exists():
            failures = int(self._failure_file.read_text() or 0) + 1
            if failures >= self._failures_before_restart:
                self._failure_file.unlink()
                self._stop_api()
            else:
                self._failure_file.write_text(str(failures))
        return 1
