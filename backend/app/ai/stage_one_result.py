"""Output of the first parsing stage (FR-1.7)."""

from dataclasses import dataclass

from app.ai.classification import Classification
from app.ai.client_format import ClientFormat
from app.ai.extracted_document import ExtractedDocument
from app.ai.split_section import SplitSection


@dataclass(frozen=True)
class StageOneResult:
    """Extracted text, detected client format and the classified sections. Implements FR-1.2, FR-1.3, FR-1.6."""

    document: ExtractedDocument
    client_format: ClientFormat | None
    sections: list[SplitSection]
    classifications: list[Classification]
