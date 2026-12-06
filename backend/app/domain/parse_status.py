"""Processing states of an uploaded RFP (Figure 3.49)."""

from enum import StrEnum


class ParseStatus(StrEnum):
    """States of RFP processing; rejected files are never stored (SEC-9).

    Implements FR-1.7 (Figure 3.49).
    """

    UPLOADED = "uploaded"
    PARSING = "parsing"
    CLASSIFIED = "classified"
    EXTRACTED = "extracted"
    FAILED = "failed"
