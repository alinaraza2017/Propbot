"""Accuracy, per-class recall and macro-F1 of labelled predictions (QUA-1, QUA-3)."""

from collections import Counter
from collections.abc import Sequence


class ClassificationMetrics:
    """Compares expected with predicted labels over a fixed, ordered label set.

    Macro-F1 is the unweighted mean of the per-label F1 scores over the labels
    that occur in the expected or the predicted values; a label with no true
    positive, no prediction or no support gets precision, recall or F1 of 0
    (the usual zero-division convention). Implements the QUA-1 and QUA-3 measures.
    """

    def __init__(self, labels: Sequence[str], expected: Sequence[str], predicted: Sequence[str]) -> None:
        """Count the (expected, predicted) pairs; both sequences must be equally long."""
        if len(expected) != len(predicted):
            raise ValueError("expected and predicted must have the same length")
        self._labels = list(labels)
        self._pairs = Counter(zip(expected, predicted, strict=True))
        self._count = len(expected)

    @property
    def count(self) -> int:
        """Number of compared items."""
        return self._count

    @property
    def labels(self) -> list[str]:
        """The label order used by the confusion matrix."""
        return list(self._labels)

    def accuracy(self) -> float:
        """Share of items whose prediction equals the expected label (agreement for QUA-3)."""
        if not self._count:
            return 0.0
        return sum(self._pairs[(label, label)] for label in self._labels) / self._count

    def confusion_matrix(self) -> list[list[int]]:
        """Rows are expected labels, columns predicted labels, in `labels` order."""
        return [[self._pairs[(expected, predicted)] for predicted in self._labels] for expected in self._labels]

    def per_label(self) -> dict[str, dict[str, float | int]]:
        """Precision, recall, F1 and support (number of expected items) for every label."""
        return {label: self._scores(label) for label in self._labels}

    def macro_f1(self) -> float:
        """Unweighted mean F1 over the labels that occur in the expected or predicted values."""
        scores = self.per_label()
        present = [label for label in self._labels if scores[label]["support"] or self._predicted_count(label)]
        return sum(scores[label]["f1"] for label in present) / len(present) if present else 0.0

    def _scores(self, label: str) -> dict[str, float | int]:
        true_positive = self._pairs[(label, label)]
        support = sum(count for (expected, _), count in self._pairs.items() if expected == label)
        predicted = self._predicted_count(label)
        precision = true_positive / predicted if predicted else 0.0
        recall = true_positive / support if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        return {"precision": precision, "recall": recall, "f1": f1, "support": support}

    def _predicted_count(self, label: str) -> int:
        return sum(count for (_, predicted), count in self._pairs.items() if predicted == label)
