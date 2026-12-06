"""Result of an embedding call (FR-3.9, OPS-3)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EmbeddingResult:
    """One 1536-dimension vector per input text and the tokens used. Implements FR-3.9, OPS-3."""

    vectors: list[list[float]]
    tokens: int
