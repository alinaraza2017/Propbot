"""Project vault on the local file system (FR-9.1, FR-9.2, FR-9.5)."""

import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from app.core.errors import NotFoundError
from app.domain.vault_folder import VaultFolder
from app.infrastructure.vault_entry import VaultEntry

_DIRECTORY_MODE: Final = 0o700
_FILE_MODE: Final = 0o600


class FileVault:
    """Reads and writes files under <root>/<org_id>/<project_id>/<folder>/ on the local server.

    No external storage API is used (FR-9.5). Folders and files are readable
    only by the service account (SEC-10), and nothing is deleted (SEC-11).
    Implements FR-9.1, FR-9.2, FR-9.5, FR-12.2.
    """

    def __init__(self, root: Path) -> None:
        """Keep the vault root directory."""
        self._root = root.resolve()

    def create_root(self, org_id: uuid.UUID) -> None:
        """Create the organisation's vault root (Figure 3.45). Implements FR-12.2."""
        self._make_directory(self._root / str(org_id))

    def create_folders(self, org_id: uuid.UUID, project_id: uuid.UUID) -> None:
        """Create /RFP, /Drafts, /Approved and /Submission of a project (Figure 3.48). Implements FR-9.1."""
        for folder in VaultFolder:
            self._make_directory(self._root / str(org_id) / str(project_id) / folder.value)

    def save(
        self,
        org_id: uuid.UUID,
        project_id: uuid.UUID | None,
        folder: VaultFolder | None,
        file_name: str,
        content: bytes,
    ) -> str:
        """Store `content` without overwriting an existing file and return its vault-relative path.

        Implements FR-9.2, FR-9.5.
        """
        directory = self._root / str(org_id)
        if project_id is not None and folder is not None:
            directory = directory / str(project_id) / folder.value
        self._make_directory(directory)
        target = self._free_path(directory, file_name)
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, _FILE_MODE)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
        return target.relative_to(self._root).as_posix()

    def read(self, org_id: uuid.UUID, relative_path: str) -> bytes:
        """Return the bytes of a stored file of `org_id`. Implements FR-12.2."""
        return self.absolute_path(org_id, relative_path).read_bytes()

    def absolute_path(self, org_id: uuid.UUID, relative_path: str) -> Path:
        """Resolve a vault-relative path; refuse paths outside the organisation's root (SEC-3)."""
        org_root = self._root / str(org_id)
        candidate = (self._root / relative_path).resolve()
        if not candidate.is_relative_to(org_root) or not candidate.is_file():
            raise NotFoundError("File not found.")
        return candidate

    def list_folder(self, org_id: uuid.UUID, project_id: uuid.UUID, folder: VaultFolder) -> list[VaultEntry]:
        """List the files of one project folder, newest first. Implements FR-9.1."""
        directory = self._root / str(org_id) / str(project_id) / folder.value
        if not directory.is_dir():
            return []
        entries = [self._entry(path) for path in directory.iterdir() if path.is_file()]
        return sorted(entries, key=lambda entry: entry.modified_at, reverse=True)

    def _entry(self, path: Path) -> VaultEntry:
        stat = path.stat()
        return VaultEntry(
            path.name, path.relative_to(self._root).as_posix(), stat.st_size, datetime.fromtimestamp(stat.st_mtime, UTC)
        )

    @staticmethod
    def _free_path(directory: Path, file_name: str) -> Path:
        candidate = directory / file_name
        stem, suffix = candidate.stem, candidate.suffix
        counter = 2
        while candidate.exists():
            candidate = directory / f"{stem} ({counter}){suffix}"
            counter += 1
        return candidate

    @staticmethod
    def _make_directory(directory: Path) -> None:
        directory.mkdir(mode=_DIRECTORY_MODE, parents=True, exist_ok=True)
