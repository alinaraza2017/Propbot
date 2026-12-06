"""Detection of a file's real type from its content (SEC-9)."""

import io
import zipfile
from typing import Final

from app.security.file_kind import FileKind

_PDF_MAGIC: Final = b"%PDF-"
_PNG_MAGIC: Final = b"\x89PNG\r\n\x1a\n"
_JPG_MAGIC: Final = b"\xff\xd8\xff"
_ZIP_MAGIC: Final = b"PK\x03\x04"
_OFFICE_MARKERS: Final = {FileKind.DOCX: "word/document.xml", FileKind.XLSX: "xl/workbook.xml"}


class FileSignature:
    """Identifies PDF, DOCX, XLSX, JPG and PNG files by their bytes, not their extension. Implements SEC-9."""

    def detect(self, content: bytes) -> FileKind | None:
        """Return the kind whose signature `content` carries, or None."""
        if content.startswith(_PDF_MAGIC):
            return FileKind.PDF
        if content.startswith(_PNG_MAGIC):
            return FileKind.PNG
        if content.startswith(_JPG_MAGIC):
            return FileKind.JPG
        if content.startswith(_ZIP_MAGIC):
            return self._office_kind(content)
        return None

    @staticmethod
    def _office_kind(content: bytes) -> FileKind | None:
        try:
            names = set(zipfile.ZipFile(io.BytesIO(content)).namelist())
        except zipfile.BadZipFile:
            return None
        return next((kind for kind, marker in _OFFICE_MARKERS.items() if marker in names), None)
