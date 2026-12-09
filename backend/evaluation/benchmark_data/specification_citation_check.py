"""Check that every drafted specification quotes text that is on the cited datasheet page."""

import re
from pathlib import Path

import fitz

from evaluation.benchmark_data.specification_table import SpecificationRow

_WHITESPACE = re.compile(r"\s+")


class SpecificationCitationCheck:
    """Looks up the `evidence` quotation of each row on page `page` of `source_file`.

    The check proves that the quotation exists on the cited page; it does not replace the team's
    reading of the datasheet (the `verified` column). Whitespace is ignored when comparing.
    Supports the datasheet import of FR-3.2 (D10).
    """

    def __init__(self, datasheet_dir: Path) -> None:
        """Keep the folder with the original datasheets."""
        self._datasheet_dir = datasheet_dir
        self._pages: dict[Path, list[str]] = {}

    def problems(self, rows: list[SpecificationRow]) -> list[str]:
        """One message per row whose file, page or quotation cannot be found; empty when all rows are cited."""
        return [message for row in rows if (message := self._problem(row))]

    def _problem(self, row: SpecificationRow) -> str:
        path = self._datasheet_dir / row.values["source_file"]
        if not path.is_file():
            return f"{row.label}: datasheet '{row.values['source_file']}' not found"
        pages = self._pages_of(path)
        number = int(row.values["page"]) if row.values["page"].isdigit() else 0
        if not 1 <= number <= len(pages):
            return f"{row.label}: page '{row.values['page']}' is not a page of {path.name}"
        quotation = self._normalised(row.values["evidence"])
        if not quotation or quotation not in pages[number - 1]:
            return f"{row.label}: the quotation is not on page {number} of {path.name}"
        return ""

    def _pages_of(self, path: Path) -> list[str]:
        if path not in self._pages:
            with fitz.open(path) as document:
                self._pages[path] = [self._normalised(page.get_text()) for page in document]
        return self._pages[path]

    @staticmethod
    def _normalised(text: str) -> str:
        return _WHITESPACE.sub(" ", text).strip()
