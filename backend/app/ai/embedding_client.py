"""text-embedding-3-small embeddings (Figure 3.26)."""

from typing import Final

from app.ai.embedding_result import EmbeddingResult
from app.ai.openai_service import OpenAIService
from app.ai.text_embedder import TextEmbedder

_BATCH_SIZE: Final = 256


class EmbeddingClient(OpenAIService, TextEmbedder):
    """Turns texts into 1536-dimension vectors with text-embedding-3-small. Implements FR-3.9, REL-5."""

    def embed(self, texts: list[str]) -> EmbeddingResult:
        """Embed `texts` in batches and return the vectors in input order. Implements FR-3.9."""
        vectors: list[list[float]] = []
        tokens = 0
        for start in range(0, len(texts), _BATCH_SIZE):
            batch = texts[start : start + _BATCH_SIZE]
            response = self._call(lambda batch=batch: self._client.embeddings.create(model=self._model, input=batch))
            vectors.extend(item.embedding for item in sorted(response.data, key=lambda item: item.index))
            tokens += response.usage.total_tokens
        return EmbeddingResult(vectors, tokens)
