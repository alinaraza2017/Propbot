"""Raw text extraction from PDF and Word files (FR-1.2, Figure 3.27 extractText())."""

import io
import re
import statistics
from typing import Final

import docx
import fitz

from app.ai.extracted_document import ExtractedDocument
from app.ai.text_block import TextBlock
from app.core.errors import ValidationFailedError
from app.security.file_kind import FileKind

_BOLD_FLAG: Final = 16
_WORD_HEADING_STYLE: Final = re.compile(r"^(?:Heading|Title)\s*(\d*)$", re.IGNORECASE)
_WORDS_PER_DOCX_PAGE: Final = 500


class DocumentTextExtractor:
    """Reads text lines with font size and bold flag from PDFs (PyMuPDF) and paragraphs with heading
    styles from .docx files (python-docx). Implements FR-1.2.
    """

    def extract(self, content: bytes, kind: FileKind) -> ExtractedDocument:
        """Return the text blocks of the file; raise ValidationFailedError when no text can be read."""
        document = self._pdf(content) if kind is FileKind.PDF else self._docx(content)
        if not any(block.text for block in document.blocks):
            raise ValidationFailedError(
                "No text could be extracted. The file may be a scanned image; upload a text-based PDF or DOCX."
            )
        return document

    @staticmethod
    def _pdf(content: bytes) -> ExtractedDocument:
        blocks: list[TextBlock] = []
        with fitz.open(stream=content, filetype="pdf") as pdf:
            for page_number, page in enumerate(pdf, start=1):
                for block in page.get_text("dict")["blocks"]:
                    for line in block.get("lines", []):
                        spans = [span for span in line["spans"] if span["text"].strip()]
                        if not spans:
                            continue
                        text = " ".join(span["text"].strip() for span in spans)
                        size = statistics.fmean(span["size"] for span in spans)
                        is_bold = all(span["flags"] & _BOLD_FLAG or "bold" in span["font"].lower() for span in spans)
                        blocks.append(TextBlock(text, page_number, round(size, 1), is_bold))
            return ExtractedDocument(tuple(blocks), pdf.page_count)

    @staticmethod
    def _docx(content: bytes) -> ExtractedDocument:
        word = docx.Document(io.BytesIO(content))
        blocks: list[TextBlock] = []
        word_count = 0
        for paragraph in word.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            word_count += len(text.split())
            style = _WORD_HEADING_STYLE.match(paragraph.style.name if paragraph.style else "")
            level = int(style.group(1) or 1) if style else None
            is_bold = bool(paragraph.runs) and all(run.bold for run in paragraph.runs if run.text.strip())
            # Word files have no fixed pages; the estimate is used only for display and FR-1.7 sizing.
            blocks.append(TextBlock(text, 1 + word_count // _WORDS_PER_DOCX_PAGE, 0.0, is_bold, level))
        for table in word.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    blocks.append(TextBlock(" | ".join(dict.fromkeys(cells)), blocks[-1].page if blocks else 1))
        page_count = max((block.page for block in blocks), default=1)
        return ExtractedDocument(tuple(blocks), page_count)
