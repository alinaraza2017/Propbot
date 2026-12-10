"""Agreement between two labellers: percent agreement and Cohen's kappa."""

from collections import Counter
from collections.abc import Sequence


class LabelAgreement:
    """Compares the labels two labellers gave to the same items.

    Percent agreement is the share of items with the same label. Cohen's kappa
    corrects it for the agreement expected by chance from the label frequencies of
    each labeller: (observed - expected) / (1 - expected). When chance agreement is
    already 1 (both labellers always used the same single label) kappa is 1.0.
    Supports the labelling protocol of QUA-1-QUA-3.
    """

    def __init__(self, labels_a: Sequence[str], labels_b: Sequence[str]) -> None:
        """Keep the two label lists; they must be equally long (item i is the same item in both)."""
        if len(labels_a) != len(labels_b):
            raise ValueError("both labellers must label the same items")
        self._labels_a = list(labels_a)
        self._labels_b = list(labels_b)

    @property
    def count(self) -> int:
        """Number of compared items."""
        return len(self._labels_a)

    def percent_agreement(self) -> float:
        """Share of items (0-100) that both labellers gave the same label; 0.0 without items."""
        if not self.count:
            return 0.0
        same = sum(label_a == label_b for label_a, label_b in zip(self._labels_a, self._labels_b, strict=True))
        return 100 * same / self.count

    def cohen_kappa(self) -> float:
        """Cohen's kappa; 0.0 without items."""
        if not self.count:
            return 0.0
        observed = self.percent_agreement() / 100
        counts_a, counts_b = Counter(self._labels_a), Counter(self._labels_b)
        expected = sum(counts_a[label] * counts_b[label] for label in counts_a) / self.count**2
        if expected == 1:
            return 1.0
        return (observed - expected) / (1 - expected)
