"""One stored file of a vault folder (W-26)."""

from datetime import datetime

from pydantic import BaseModel

from app.infrastructure.vault_entry import VaultEntry


class VaultFileResponse(BaseModel):
    """File name, size and time it was saved. Implements FR-9.1, FR-9.2."""

    name: str
    size_bytes: int
    saved_at: datetime

    @classmethod
    def of(cls, entry: VaultEntry) -> "VaultFileResponse":
        """Build the response from a vault entry."""
        return cls(name=entry.name, size_bytes=entry.size_bytes, saved_at=entry.modified_at)
