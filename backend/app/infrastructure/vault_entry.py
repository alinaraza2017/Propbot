"""One file listed from the project vault (FR-9.1)."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class VaultEntry:
    """Name, vault-relative path, size and modification time of a stored file. Implements FR-9.1."""

    name: str
    path: str
    size_bytes: int
    modified_at: datetime
