"""File types the platform accepts (FR-1.1, SEC-9)."""

from enum import StrEnum


class FileKind(StrEnum):
    """Accepted file types, named by their extension. Implements SEC-9."""

    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    JPG = "jpg"
    PNG = "png"
