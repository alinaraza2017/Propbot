"""Interface of the embedding providers (Figure 3.26)."""

from abc import ABC, abstractmethod

from app.ai.embedding_result import EmbeddingResult


class TextEmbedder(ABC):
    """Turns texts into vectors for the descriptive matching. Implements FR-3.9."""

    @property
    @abstractmethod
    def model(self) -> str:
        """Name of the embedding model, recorded with its token usage (OPS-3)."""

    @abstractmethod
    def embed(self, texts: list[str]) -> EmbeddingResult:
        """Embed `texts` and return the vectors in input order. Implements FR-3.9."""
