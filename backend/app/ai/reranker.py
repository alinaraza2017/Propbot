"""Cross-encoder reranking with cross-encoder/ms-marco-MiniLM-L-6-v2 (FR-3.9, SI-5)."""

import math
import threading
from collections.abc import Sequence
from pathlib import Path
from typing import Any


class Reranker:
    """Scores (query, passage) pairs with a local cross-encoder and maps each logit to 0-1 with a sigmoid.

    The model is loaded on first use from the model cache; calls are serialised
    because the model is not thread-safe. Implements FR-3.9, SI-5.
    """

    def __init__(self, model_name: str, cache_dir: Path, batch_size: int) -> None:
        """Keep the model name, cache folder and batch size."""
        self._model_name = model_name
        self._cache_dir = cache_dir
        self._batch_size = batch_size
        self._model: Any = None
        self._lock = threading.Lock()

    @property
    def model(self) -> str:
        """Name of the cross-encoder."""
        return self._model_name

    def score(self, pairs: Sequence[tuple[str, str]]) -> list[float]:
        """One 0-1 relevance score per (query, passage) pair, in input order. Implements FR-3.9."""
        if not pairs:
            return []
        with self._lock:
            model = self._load()
            # Identity keeps the raw logits; the sigmoid below gives the 0-1 scale of D9.
            from torch import nn

            logits = model.predict(list(pairs), batch_size=self._batch_size, activation_fct=nn.Identity())
        return [1.0 / (1.0 + math.exp(-float(logit))) for logit in logits]

    def _load(self) -> Any:
        if self._model is None:
            # Imported here so the API starts without loading torch until compliance runs.
            from sentence_transformers import CrossEncoder

            self._model = CrossEncoder(self._model_name, device="cpu", cache_dir=str(self._cache_dir))
        return self._model
