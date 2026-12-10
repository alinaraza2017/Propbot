"""Labelling sheets with the sections of benchmark RFPs (QUA-1)."""

import random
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
    An RFP with more than `max_sections` sections gets a random sample of `max_sections`
    sections (fixed seed, kept in document order, `section_id` = position in the full
    list) on the sheet; the full list goes to `full_dir`. Supports QUA-1.
    """

    def __init__(self, exporter: SectionExporter, start_chars: int, max_sections: int, seed: int) -> None:
        """Keep the production section exporter, the preview length and the sampling rule."""
        self._exporter = exporter
        self._start_chars = start_chars
        self._max_sections = max_sections
        self._seed = seed

    def export(self, rfp_path: Path, output_dir: Path, full_dir: Path) -> tuple[int, int]:
        """Write the sheet into `output_dir` and the full list into `full_dir`; return (all, on the sheet)."""
        rows = self._exporter.rows([rfp_path])
        BenchmarkCsv.write(full_dir / f"{rfp_path.stem}_sections_full.csv", LABELLING_COLUMNS, self._table(rows))
        sampled = rows
        if len(rows) > self._max_sections:
            chosen = sorted(random.Random(self._seed).sample(range(len(rows)), self._max_sections))
            sampled = [rows[index] for index in chosen]
        BenchmarkCsv.write(output_dir / f"{rfp_path.stem}_sections.csv", LABELLING_COLUMNS, self._table(sampled))
        return len(rows), len(sampled)

    def _table(self, rows) -> list[tuple]:
        return [
            (position, heading, text[: self._start_chars], page, category, file_name, position, text)
            for file_name, position, page, heading, text, category in rows
        ]
