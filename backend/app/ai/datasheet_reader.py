"""Reads OEM datasheet PDFs with PyMuPDF (D10)."""

import fitz

from app.ai.datasheet_page import DatasheetPage


class DatasheetReader:
    """Returns the text and table rows of every page of a datasheet PDF.

    Tables are found with PyMuPDF `Page.find_tables()`; a table's first row is
    treated as its header when none of its cells contains a digit. Implements FR-3.2, FR-3.9.
    """

    def read(self, content: bytes) -> list[DatasheetPage]:
        """All pages of the PDF in order, numbered from 1."""
        with fitz.open(stream=content, filetype="pdf") as document:
            return [
                DatasheetPage(index + 1, page.get_text("text"), self._table_rows(page))
                for index, page in enumerate(document)
            ]

    @staticmethod
    def _table_rows(page: fitz.Page) -> tuple[tuple[str, ...], ...]:
        rows: list[tuple[str, ...]] = []
        for table in page.find_tables().tables:
            extracted = [tuple(" ".join((cell or "").split()) for cell in row) for row in table.extract()]
            if extracted and not any(character.isdigit() for cell in extracted[0] for character in cell):
                extracted = extracted[1:]
            rows.extend(extracted)
        return tuple(rows)
