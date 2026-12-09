"""File written to the project vault by an export (FR-3.7)."""

from pydantic import BaseModel


class ExportedFileResponse(BaseModel):
    """Vault folder and file name of the exported document. Implements FR-3.7, FR-9.2."""

    folder: str
    file_name: str
