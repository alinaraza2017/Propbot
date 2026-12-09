"""Test double of EmbeddingClient."""

import re
import zlib

from app.ai.embedding_result import EmbeddingResult
from app.core.errors import AiServiceUnavailableError

_DIMENSIONS = 64
_WORD = re.compile(r"[a-z0-9]+")


class FakeEmbeddingClient:
    """Bag-of-words vectors (hashed words) instead of text-embedding-3-small; records every call."""

    model = "fake-embedding"

    def __init__(self, is_failing: bool = False) -> None:
        """Optionally fail like an OpenAI outage."""
        self.is_failing = is_failing
        self.calls: list[list[str]] = []

    def embed(self, texts: list[str]) -> EmbeddingResult:
        """One hashed word-count vector per text; 1 token per text."""
        self.calls.append(list(texts))
        if self.is_failing:
            raise AiServiceUnavailableError(
                "The AI service is unavailable. Your saved data is unchanged; please retry."
            )
        return EmbeddingResult([self._vector(text) for text in texts], len(texts))

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * _DIMENSIONS
        for word in _WORD.findall(text.lower()):
            vector[zlib.crc32(word.encode()) % _DIMENSIONS] += 1.0
        return vector
