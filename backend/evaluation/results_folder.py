"""Timestamped output folder of one benchmark run."""

import json
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from evaluation.benchmark_csv import BenchmarkCsv


class ResultsFolder:
    """Creates `<root>/<UTC timestamp>-<run name>/` and writes the run's files into it.

    Every run writes `run.json` with the inputs, the run metadata and the
    summary, so results are only ever copied from these files. Supports QUA-1-QUA-3.
    """

    def __init__(self, root: Path, run_name: str, started_at: datetime | None = None) -> None:
        """Create the folder for a run that started at `started_at` (now by default)."""
        stamp = (started_at or datetime.now(UTC)).strftime("%Y%m%dT%H%M%SZ")
        self._path = root / f"{stamp}-{run_name}"
        self._path.mkdir(parents=True)

    @property
    def path(self) -> Path:
        """The folder of this run."""
        return self._path

    def write_json(self, file_name: str, content: dict[str, Any]) -> Path:
        """Write `content` as indented JSON."""
        target = self._path / file_name
        target.write_text(json.dumps(content, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        return target

    def write_csv(self, file_name: str, columns: Sequence[str], rows: Iterable[Sequence[object]]) -> Path:
        """Write a CSV table."""
        target = self._path / file_name
        BenchmarkCsv.write(target, columns, rows)
        return target

    def file(self, file_name: str) -> Path:
        """Path of another file of this run (for example the confusion matrix PNG)."""
        return self._path / file_name
