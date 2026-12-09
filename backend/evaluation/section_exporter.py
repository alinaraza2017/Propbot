"""Export of the sections of benchmark RFPs for labelling (QUA-1)."""

from collections.abc import Sequence
from pathlib import Path
from typing import Final

from app.ai.client_format_detector import ClientFormatDetector
from app.ai.document_text_extractor import DocumentTextExtractor
from app.ai.section_splitter import SectionSplitter
from app.core.errors import ValidationFailedError
from app.security.file_kind import FileKind

SECTION_COLUMNS: Final = ("rfp_file", "position", "page", "heading", "text", "category")
RFP_KINDS: Final = {".pdf": FileKind.PDF, ".docx": FileKind.DOCX}


class SectionExporter:
    """Runs the production text extraction, client-format detection and splitter on benchmark RFPs.

    Each section becomes one CSV row with an empty `category` column for the
    team to fill in. No prediction is exported, so the labels stay independent
    of the classifier. The body is cut to the characters the classifier reads
    (classifier_input_chars), which also keeps every cell within the
    spreadsheet cell limit. Supports QUA-1.
    """

    def __init__(
        self,
        text_extractor: DocumentTextExtractor,
        format_detector: ClientFormatDetector,
        splitter: SectionSplitter,
        input_chars: int,
    ) -> None:
        """Keep the production parsing components and the classifier's input length."""
        self._text_extractor = text_extractor
        self._format_detector = format_detector
        self._splitter = splitter
        self._input_chars = input_chars

    def rows(self, rfp_paths: Sequence[Path]) -> list[tuple[str, int, int, str, str, str]]:
        """One row per section of every RFP, in file and document order."""
        rows = []
        for path in rfp_paths:
            document = self._text_extractor.extract(path.read_bytes(), self.kind_of(path))
            sections = self._splitter.split(document, self._format_detector.detect(document.full_text))
            rows += [
                (path.name, section.position, section.page, section.heading, section.text[: self._input_chars], "")
                for section in sections
            ]
        return rows

    @staticmethod
    def kind_of(path: Path) -> FileKind:
        """The file kind of a benchmark RFP; only PDF and Word files are RFPs (FR-1.1)."""
        kind = RFP_KINDS.get(path.suffix.lower())
        if kind is None:
            raise ValidationFailedError(f"{path.name}: benchmark RFPs must be PDF or DOCX files.")
        return kind
