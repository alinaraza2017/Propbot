"""Test double of Reranker."""

import re

_WORD = re.compile(r"[a-z0-9]+")


class FakeReranker:
    """Scores a pair by the share of query words found in the passage instead of running the cross-encoder."""

    model = "fake-cross-encoder"

    def __init__(self) -> None:
        """Record the scored pairs."""
        self.pairs: list[tuple[str, str]] = []

    def score(self, pairs: list[tuple[str, str]]) -> list[float]:
        """Word-overlap score in 0-1 per pair."""
        self.pairs.extend(pairs)
        return [self._overlap(query, passage) for query, passage in pairs]

    @staticmethod
    def _overlap(query: str, passage: str) -> float:
        query_words = set(_WORD.findall(query.lower()))
        passage_words = set(_WORD.findall(passage.lower()))
        return len(query_words & passage_words) / len(query_words) if query_words else 0.0
