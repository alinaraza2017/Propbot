"""The four fixed project vault folders (FR-9.1)."""

from enum import StrEnum


class VaultFolder(StrEnum):
    """Folders under /vault/<org_id>/<project_id>/ (Table 3.14). Implements FR-9.1."""

    RFP = "RFP"
    DRAFTS = "Drafts"
    APPROVED = "Approved"
    SUBMISSION = "Submission"
