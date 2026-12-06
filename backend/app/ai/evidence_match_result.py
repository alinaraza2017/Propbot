"""Result of descriptive matching for a whole matrix run (D9)."""

import uuid
from dataclasses import dataclass, field

from app.ai.ranked_passage import RankedPassage


@dataclass(frozen=True)
class EvidenceMatchResult:
    """Best passage per (query index, model id) and the embedding tokens used. Implements FR-3.9, OPS-3."""

    best: dict[tuple[int, uuid.UUID], RankedPassage] = field(default_factory=dict)
    tokens: int = 0

    def best_for(self, query_index: int, model_id: uuid.UUID) -> RankedPassage | None:
        """The top passage, or None when the model had no passage."""
        return self.best.get((query_index, model_id))
