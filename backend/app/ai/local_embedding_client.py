"""Embeddings with a local sentence-transformers model (development switch, decision I76)."""

import threading
from pathlib import Path

from app.ai.embedding_result import EmbeddingResult
from app.ai.text_embedder import TextEmbedder


class LocalEmbeddingClient(TextEmbedder):
    """Embeds texts on the server's CPU; no API call and no tokens. Implements FR-3.9."""

    def __init__(self, model_name: str, cache_dir: Path) -> None:
        """Keep the model name and the model cache; the model is loaded on first use."""
        self._model_name = model_name
        self._cache_dir = cache_dir
        self._model = None
        self._lock = threading.Lock()

    @property
    def model(self) -> str:
        """Name of the local embedding model."""
        return self._model_name

    def embed(self, texts: list[str]) -> EmbeddingResult:
        """Embed `texts` and return the vectors in input order with zero tokens. Implements FR-3.9."""
        with self._lock:
            vectors = self._loaded_model().encode(texts, show_progress_bar=False)
        return EmbeddingResult([[float(value) for value in vector] for vector in vectors], 0)

    def _loaded_model(self):
        if self._model is None:
            # Imported here because sentence-transformers is only installed in the container.
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._model_name, device="cpu", cache_folder=str(self._cache_dir))
        return self._model
