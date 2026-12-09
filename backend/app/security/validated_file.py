"""An upload that passed every check (SEC-9)."""

from dataclasses import dataclass

from app.security.file_kind import FileKind


@dataclass(frozen=True)
class ValidatedFile:
    """Safe file name, detected kind and content of an accepted upload. Implements SEC-9."""

    file_name: str
    kind: FileKind
    content: bytes

    @property
    def size_mb(self) -> float:
        """Size in megabytes."""
        return len(self.content) / (1024 * 1024)
