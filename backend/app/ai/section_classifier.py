"""Zero-shot section classification with facebook/bart-large-mnli (FR-1.3, SI-5, D3)."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from app.ai.classification import Classification
from app.ai.section_labels import SectionLabels
from app.ai.split_section import SplitSection


class SectionClassifier:
    """Sorts sections into technical, commercial, financial, legal or presales.

    The input is the heading plus the start of the body, cut to the model's token
    limit, sent in batches (D3, PER-1). The model runs locally and is loaded on
    first use from the model cache. Implements FR-1.3, SI-5.
    """

    def __init__(
        self,
        model_name: str,
        labels: SectionLabels,
        cache_dir: Path,
        batch_size: int,
        max_tokens: int,
        input_chars: int,
    ) -> None:
        """Keep the model name, label wording and the batching and truncation limits."""
        self._model_name = model_name
        self._labels = labels
        self._cache_dir = cache_dir
        self._batch_size = batch_size
        self._max_tokens = max_tokens
        self._input_chars = input_chars
        self._pipeline: Any = None
        self._category_of = {wording: category for category, wording in labels.wording.items()}

    def classify(self, sections: Sequence[SplitSection]) -> list[Classification]:
        """One classification per section, in the same order. Implements FR-1.3."""
        if not sections:
            return []
        pipeline = self.load()
        inputs = [self._truncate(pipeline.tokenizer, f"{section.heading}\n{section.text}") for section in sections]
        results = pipeline(
            inputs,
            candidate_labels=list(self._labels.wording.values()),
            hypothesis_template=self._labels.hypothesis_template,
            batch_size=self._batch_size,
        )
        results = results if isinstance(results, list) else [results]
        return [
            Classification(self._category_of[result["labels"][0]], float(result["scores"][0])) for result in results
        ]

    def _truncate(self, tokenizer: Any, text: str) -> str:
        token_ids = tokenizer.encode(text[: self._input_chars], add_special_tokens=False)[: self._max_tokens]
        return tokenizer.decode(token_ids)

    def load(self) -> Any:
        """The zero-shot pipeline, loaded from the model cache on the first call. Implements PER-1."""
        if self._pipeline is None:
            # Imported here so the API starts without loading torch until parsing is first needed.
            from transformers import pipeline

            self._pipeline = pipeline(
                "zero-shot-classification",
                model=self._model_name,
                device=-1,
                model_kwargs={"cache_dir": self._cache_dir},
            )
        return self._pipeline
