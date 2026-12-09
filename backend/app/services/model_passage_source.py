"""Evidence passages of a proposed model (D9)."""

from app.ai.datasheet_reader import DatasheetReader
from app.ai.evidence_passage import EvidencePassage
from app.ai.passage_splitter import PassageSplitter
from app.domain.proposed_model import ProposedModel
from app.infrastructure.file_vault import FileVault

SPECIFICATION_REFERENCE = "Specification"


class ModelPassageSource:
    """Collects the passages descriptive requirements are matched against: the datasheet text (when one was
    uploaded) and the confirmed specification parameters written as text. Implements FR-3.9.
    """

    def __init__(self, reader: DatasheetReader, splitter: PassageSplitter, vault: FileVault) -> None:
        """Keep the datasheet reader, the passage splitter and the vault holding the datasheets."""
        self._reader = reader
        self._splitter = splitter
        self._vault = vault

    def passages(self, model: ProposedModel) -> list[EvidencePassage]:
        """Datasheet passages followed by specification passages."""
        passages = [EvidencePassage(text, SPECIFICATION_REFERENCE) for text in model.get_specification().passages()]
        if model.datasheet_path:
            pages = self._reader.read(self._vault.read(model.org_id, model.datasheet_path))
            passages = self._splitter.split(pages) + passages
        return passages
