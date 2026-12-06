"""Checks every uploaded file before it is stored (SEC-9)."""

import re
from pathlib import PurePath
from typing import Final

from app.core.errors import FileRejectedError
from app.infrastructure.malware_scanner import MalwareScanner
from app.security.file_kind import FileKind
from app.security.file_signature import FileSignature
from app.security.validated_file import ValidatedFile

_UNSAFE_CHARACTERS: Final = re.compile(r"[^A-Za-z0-9._ ()\-]")
_EXTENSION_ALIASES: Final = {"jpeg": FileKind.JPG}


class UploadValidator:
    """Rejects files that are too large, whose content does not match an allowed type, or that carry malware.

    A rejected file is never stored and the reason is returned to the user.
    Implements SEC-9, FR-1.1.
    """

    def __init__(self, max_size_mb: int, scanner: MalwareScanner, signature: FileSignature) -> None:
        """Keep the size limit, the malware scanner and the signature detector."""
        self._max_bytes = max_size_mb * 1024 * 1024
        self._max_size_mb = max_size_mb
        self._scanner = scanner
        self._signature = signature

    @property
    def max_bytes(self) -> int:
        """Largest accepted upload in bytes."""
        return self._max_bytes

    def validate(self, file_name: str, content: bytes, allowed: frozenset[FileKind]) -> ValidatedFile:
        """Return the accepted file, or raise FileRejectedError with the reason."""
        if len(content) > self._max_bytes:
            raise FileRejectedError(f"The file is larger than {self._max_size_mb} MB.")
        if not content:
            raise FileRejectedError("The file is empty.")
        allowed_names = ", ".join(f".{kind.value}" for kind in sorted(allowed))
        detected = self._signature.detect(content)
        extension = PurePath(file_name).suffix.lower().lstrip(".")
        claimed = _EXTENSION_ALIASES.get(extension, extension)
        if detected is None or detected not in allowed or claimed != detected.value:
            raise FileRejectedError(f"Unsupported file. Allowed types: {allowed_names} (checked by file content).")
        if not self._scanner.scan(content):
            raise FileRejectedError("The file was rejected by the malware scan.")
        return ValidatedFile(self._safe_name(file_name), detected, content)

    @staticmethod
    def _safe_name(file_name: str) -> str:
        name = PurePath(file_name.replace("\\", "/")).name
        return _UNSAFE_CHARACTERS.sub("_", name)[:200] or "upload"
