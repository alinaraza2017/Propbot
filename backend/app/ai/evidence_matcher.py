"""Retrieve-then-rerank matching of descriptive requirements (D9, Figure 3.31)."""

import uuid
from collections.abc import Mapping, Sequence

import numpy as np

from app.ai.embedding_client import EmbeddingClient
from app.ai.evidence_match_result import EvidenceMatchResult
from app.ai.evidence_passage import EvidencePassage
from app.ai.ranked_passage import RankedPassage
from app.ai.reranker import Reranker


class EvidenceMatcher:
    """Finds the best datasheet passage for each descriptive requirement and model.

    All requirement texts and passages are embedded with text-embedding-3-small
    in one batched call, the top-k passages per model are taken by cosine
    similarity in memory, and the cross-encoder reranks them in one batch (PER-2).
    Implements FR-3.9.
    """

    def __init__(self, embedding_client: EmbeddingClient, reranker: Reranker, top_k: int) -> None:
        """Keep the embedding client, the reranker and the number of candidates to rerank."""
        self._embedding_client = embedding_client
        self._reranker = reranker
        self._top_k = top_k

    @property
    def model(self) -> str:
        """Embedding model whose tokens are recorded (OPS-3)."""
        return self._embedding_client.model

    def match(
        self, queries: Sequence[str], passages_by_model: Mapping[uuid.UUID, Sequence[EvidencePassage]]
    ) -> EvidenceMatchResult:
        """The top-ranked passage for every (query, model). Implements FR-3.9."""
        models = [model_id for model_id, passages in passages_by_model.items() if passages]
        if not queries or not models:
            return EvidenceMatchResult()
        passages = [passage for model_id in models for passage in passages_by_model[model_id]]
        embedded = self._embedding_client.embed([*queries, *(passage.text for passage in passages)])
        vectors = self._normalised(embedded.vectors)
        query_vectors, passage_vectors = vectors[: len(queries)], vectors[len(queries) :]
        candidates = self._candidates(query_vectors, passage_vectors, models, passages_by_model)
        scores = self._reranker.score([(queries[query], passages[index].text) for query, _, index in candidates])
        best: dict[tuple[int, uuid.UUID], RankedPassage] = {}
        for (query, model_id, index), score in zip(candidates, scores, strict=True):
            current = best.get((query, model_id))
            if current is None or score > current.score:
                best[(query, model_id)] = RankedPassage(passages[index], score)
        return EvidenceMatchResult(best, embedded.tokens)

    def _candidates(
        self,
        query_vectors: np.ndarray,
        passage_vectors: np.ndarray,
        models: Sequence[uuid.UUID],
        passages_by_model: Mapping[uuid.UUID, Sequence[EvidencePassage]],
    ) -> list[tuple[int, uuid.UUID, int]]:
        similarities = query_vectors @ passage_vectors.T
        candidates: list[tuple[int, uuid.UUID, int]] = []
        start = 0
        for model_id in models:
            end = start + len(passages_by_model[model_id])
            for query, row in enumerate(similarities[:, start:end]):
                top = np.argsort(-row)[: self._top_k]
                candidates.extend((query, model_id, start + int(index)) for index in top)
            start = end
        return candidates

    @staticmethod
    def _normalised(vectors: Sequence[Sequence[float]]) -> np.ndarray:
        matrix = np.asarray(vectors, dtype=float)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        return matrix / np.where(norms == 0, 1.0, norms)
