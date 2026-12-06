"""One section produced by the splitter (D1)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SplitSection:
    """Position in the document, heading, body text and first page. Implements FR-1.3."""

    position: int
    heading: str
    text: str
    page: int
