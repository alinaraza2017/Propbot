"""Builds small synthetic RFP files for tests (no real RFP content)."""

import io

import docx
import fitz


class RfpFiles:
    """Creates .docx and .pdf test documents from (heading, paragraphs) pairs."""

    @staticmethod
    def docx(sections: list[tuple[str, list[str]]]) -> bytes:
        """A Word file with one Heading 1 per section."""
        document = docx.Document()
        for heading, paragraphs in sections:
            document.add_heading(heading, level=1)
            for paragraph in paragraphs:
                document.add_paragraph(paragraph)
        buffer = io.BytesIO()
        document.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def pdf(lines: list[str]) -> bytes:
        """A one-page PDF with one text line per entry."""
        document = fitz.open()
        page = document.new_page()
        for index, line in enumerate(lines):
            page.insert_text((50, 60 + index * 18), line, fontsize=11)
        return document.tobytes()
