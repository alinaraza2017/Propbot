"""Telecom client format detection (FR-1.6, Figure 3.27 detectClientFormat())."""

from app.ai.client_format import ClientFormat


class ClientFormatDetector:
    """Finds the client whose detection strings occur in the RFP text (case-insensitive string matching).

    Returns None when no supported format matches, so the generic rules apply. Implements FR-1.6.
    """

    def __init__(self, formats: tuple[ClientFormat, ...]) -> None:
        """Keep the client format dictionary."""
        self._formats = formats

    def detect(self, text: str) -> ClientFormat | None:
        """The first client format whose detection string appears in `text`, or None."""
        lowered = text.lower()
        for client_format in self._formats:
            if any(marker.lower() in lowered for marker in client_format.detection_strings if marker):
                return client_format
        return None
