"""One checklist item (W-11)."""

import uuid
from datetime import datetime
from pathlib import PurePosixPath

from pydantic import BaseModel

from app.domain.checklist_item import ChecklistItem
from app.domain.team import Team


class ChecklistItemResponse(BaseModel):
    """Document name, type, team, collection state and attached file. Implements FR-2.1-FR-2.4, FR-2.7."""

    item_id: uuid.UUID
    document_name: str
    is_mandatory: bool
    responsible_team: Team
    is_collected: bool
    is_custom: bool
    source_sentence: str | None
    file_name: str | None
    collected_at: datetime | None

    @classmethod
    def of(cls, item: ChecklistItem) -> "ChecklistItemResponse":
        """Build the response; the attached file is named by its vault file name (in /Drafts)."""
        return cls(
            item_id=item.item_id,
            document_name=item.document_name,
            is_mandatory=item.is_mandatory,
            responsible_team=Team(item.responsible_team),
            is_collected=item.is_collected,
            is_custom=item.is_custom,
            source_sentence=item.source_sentence,
            file_name=PurePosixPath(item.file_path).name if item.file_path else None,
            collected_at=item.collected_at,
        )
