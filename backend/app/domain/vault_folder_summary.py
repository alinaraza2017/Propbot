"""One folder of a project vault with its file count (W-26)."""

from dataclasses import dataclass

from app.domain.vault_folder import VaultFolder


@dataclass(frozen=True)
class VaultFolderSummary:
    """Folder name and number of stored files. Implements FR-9.1."""

    folder: VaultFolder
    file_count: int
