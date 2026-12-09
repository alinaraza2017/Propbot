"""Labelling sheets with the sections of benchmark RFPs (QUA-1)."""

from pathlib import Path
from typing import Final

from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.section_exporter import SectionExporter

LABELLING_COLUMNS: Final = ("section_id", "heading", "text_start", "page", "category", "rfp_file", "position", "text")


class LabellingSectionExporter:
    """Writes `<rfp_id>_sections.csv` for one RFP: the columns a labeller needs, with an empty category.

    The first five columns are the labelling sheet (section number, heading, the
    first characters of the body, page, category to fill in). `rfp_file`, `position`
    and `text` follow so that the same file can be read by `qua1` after labelling;
    `text` is the production classifier input, `position` equals `section_id`. No
    predicted category is written, so the labels stay independent of the model.
    Supports QUA-1.
    """

    def __init__(self, exporter: SectionExporter, start_chars: int) -> None:
        """Keep the production section exporter and the length of the `text_start` preview."""
        self._exporter = exporter
        self._start_chars = start_chars

    def export(self, rfp_path: Path, output_dir: Path) -> int:
        """Write the sheet of `rfp_path` into `output_dir` and return the number of sections."""
        rows = self._exporter.rows([rfp_path])
        BenchmarkCsv.write(
            output_dir / f"{rfp_path.stem}_sections.csv",
            LABELLING_COLUMNS,
            (
                (position, heading, text[: self._start_chars], page, category, file_name, position, text)
                for file_name, position, page, heading, text, category in rows
            ),
        )
        return len(rows)
