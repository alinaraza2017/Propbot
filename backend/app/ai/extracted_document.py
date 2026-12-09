"""Raw text of an RFP as returned by the text extractor (FR-1.2)."""

from dataclasses import dataclass

from app.ai.text_block import TextBlock


@dataclass(frozen=True)
class ExtractedDocument:
    """Ordered text blocks and the page count. Implements FR-1.2."""

    blocks: tuple[TextBlock, ...]
    page_count: int

    @property
    def full_text(self) -> str:
        """All block texts joined by newlines."""
        return "\n".join(block.text for block in self.blocks)
