"""Reading and writing the CSV files of the benchmark (QUA-1, QUA-2, QUA-3)."""

import csv
from collections.abc import Iterable, Sequence
from pathlib import Path

from app.core.errors import ValidationFailedError


class BenchmarkCsv:
    """UTF-8 CSV files with a header row; missing columns are reported by name. Supports QUA-1-QUA-3."""

    @staticmethod
    def read(path: Path, required_columns: Sequence[str]) -> list[dict[str, str]]:
        """Rows of `path` as dictionaries with stripped values; raise ValidationFailedError when a column is missing."""
        # utf-8-sig accepts files saved by Excel, which start with a byte-order mark.
        with path.open(newline="", encoding="utf-8-sig") as csv_file:
            reader = csv.DictReader(csv_file)
            missing = [column for column in required_columns if column not in (reader.fieldnames or [])]
            if missing:
                raise ValidationFailedError(f"{path.name}: missing column(s) {', '.join(missing)}.")
            return [{key: (value or "").strip() for key, value in row.items() if key} for row in reader]

    @staticmethod
    def write(path: Path, columns: Sequence[str], rows: Iterable[Sequence[object]]) -> None:
        """Write a header row and `rows` to `path`."""
        with path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(columns)
            writer.writerows(rows)
