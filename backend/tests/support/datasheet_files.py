"""Builds synthetic datasheet PDFs for tests (no real OEM data)."""

import fitz


class DatasheetFiles:
    """Creates PDFs with one text line per entry, one list of lines per page."""

    @staticmethod
    def pdf(pages: list[list[str]]) -> bytes:
        """A PDF whose n-th page holds the n-th list of lines."""
        document = fitz.open()
        for lines in pages:
            page = document.new_page()
            for index, line in enumerate(lines):
                page.insert_text((50, 60 + index * 18), line, fontsize=11)
        return document.tobytes()
