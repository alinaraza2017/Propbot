"""Splits datasheet text into evidence passages (D9)."""

from collections.abc import Sequence

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.ai.datasheet_page import DatasheetPage
from app.ai.evidence_passage import EvidencePassage


class PassageSplitter:
    """Cuts each datasheet page into overlapping passages with LangChain's RecursiveCharacterTextSplitter.

    Implements FR-3.9.
    """

    def __init__(self, chunk_chars: int, overlap_chars: int) -> None:
        """Configure passage size and overlap (settings `passage_chunk_chars`, `passage_chunk_overlap`)."""
        self._splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_chars, chunk_overlap=overlap_chars)

    def split(self, pages: Sequence[DatasheetPage]) -> list[EvidencePassage]:
        """Passages of every page, each referencing its page number."""
        return [
            EvidencePassage(" ".join(chunk.split()), f"Datasheet p.{page.number}")
            for page in pages
            for chunk in self._splitter.split_text(page.text)
            if chunk.strip()
        ]
