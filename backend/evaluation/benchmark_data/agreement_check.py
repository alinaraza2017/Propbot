"""Comparison of two labellers' files item by item (suffix _A and _B)."""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from app.domain.document_name import DocumentName
from evaluation.benchmark_csv import BenchmarkCsv

SUFFIX_A: Final = "_A"
SUFFIX_B: Final = "_B"
DISAGREEMENT_COLUMNS: Final = ("file", "item", "context", "label_a", "label_b", "kind")


@dataclass(frozen=True)
class Disagreement:
    """One item the two labellers must resolve, with the reason."""

    file: str
    item: str
    context: str
    label_a: str
    label_b: str
    kind: str

    def as_row(self) -> tuple[str, ...]:
        """The CSV row of this disagreement, in `DISAGREEMENT_COLUMNS` order."""
        return (self.file, self.item, self.context, self.label_a, self.label_b, self.kind)


@dataclass(frozen=True)
class PairComparison:
    """Labels of the items both labellers filled in, and every item that needs resolving."""

    labels_a: tuple[str, ...]
    labels_b: tuple[str, ...]
    disagreements: tuple[Disagreement, ...]


class AgreementCheck:
    """Aligns the rows of a `_A` file and its `_B` file by a key column and collects the differences.

    Items are matched by the key column; for checklist files, whose rows have no number, the
    key is the document name in its normalised form (`DocumentName.key`). An item is listed
    as a disagreement when the labels differ, when one labeller left the label empty, or when
    only one file has the item. Only items with a label from both labellers enter the kappa.
    Supports the labelling protocol of QUA-1-QUA-3.
    """

    def __init__(self, key_column: str, label_column: str, context_column: str) -> None:
        """Keep the column that identifies an item, the column holding the label and one column shown as context."""
        self._key_column = key_column
        self._label_column = label_column
        self._context_column = context_column

    @staticmethod
    def partner_of(file_a: Path) -> Path:
        """The `_B` file that belongs to `file_a`; raise ValueError when the name has no `_A` suffix."""
        if not file_a.stem.endswith(SUFFIX_A):
            raise ValueError(f"{file_a.name}: the name of labeller A's file must end with {SUFFIX_A}")
        return file_a.with_name(f"{file_a.stem[: -len(SUFFIX_A)]}{SUFFIX_B}{file_a.suffix}")

    def compare(self, file_a: Path, file_b: Path) -> PairComparison:
        """Compare the two files of one RFP (or one case list)."""
        columns = [self._key_column, self._label_column]
        rows_a = self._by_key(BenchmarkCsv.read(file_a, columns))
        rows_b = self._by_key(BenchmarkCsv.read(file_b, columns))
        labels_a: list[str] = []
        labels_b: list[str] = []
        disagreements: list[Disagreement] = []
        name = file_a.stem.removesuffix(SUFFIX_A)
        for key in sorted(rows_a.keys() | rows_b.keys()):
            row_a, row_b = rows_a.get(key), rows_b.get(key)
            label_a, label_b = self._label(row_a), self._label(row_b)
            item = (row_a or row_b or {}).get(self._key_column, key)
            context = (row_a or row_b or {}).get(self._context_column, "")
            kind = self._kind(row_a, row_b, label_a, label_b)
            if kind:
                disagreements.append(Disagreement(name, item, context, label_a, label_b, kind))
            elif label_a and label_b:
                labels_a.append(label_a)
                labels_b.append(label_b)
        return PairComparison(tuple(labels_a), tuple(labels_b), tuple(disagreements))

    def _by_key(self, rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
        return {self._normalised(row[self._key_column]): row for row in rows}

    def _normalised(self, key: str) -> str:
        return DocumentName.key(key) if self._key_column == "document_name" else key

    def _label(self, row: dict[str, str] | None) -> str:
        return row[self._label_column].lower() if row else ""

    @staticmethod
    def _kind(row_a: dict[str, str] | None, row_b: dict[str, str] | None, label_a: str, label_b: str) -> str:
        """The reason the item must be resolved; empty when the labellers agree on a filled-in label."""
        if row_a is None or row_b is None:
            return "only in B" if row_a is None else "only in A"
        if not label_a or not label_b:
            return "label missing in " + ("A and B" if not label_a and not label_b else "A" if not label_a else "B")
        return "labels differ" if label_a != label_b else ""
