"""Runs a job at start-up and then at a fixed interval inside the API process."""

import asyncio
import logging
from collections.abc import Callable

_logger = logging.getLogger(__name__)


class DailyJobRunner:
    """Simple in-process scheduler for the daily task check (decision I87).

    The job runs in a worker thread so the API keeps answering. A failed run is logged and
    the next run still happens. Implements FR-17.4.
    """

    def __init__(self, job: Callable[[], object], interval_seconds: float) -> None:
        """Keep the job and the configured interval (OPS-5)."""
        self._job = job
        self._interval_seconds = interval_seconds

    async def run_forever(self) -> None:
        """Run the job now and then once per interval until the task is cancelled."""
        while True:
            try:
                await asyncio.to_thread(self._job)
            except Exception:
                _logger.exception("scheduled job failed")
            await asyncio.sleep(self._interval_seconds)
