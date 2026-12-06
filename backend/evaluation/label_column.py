"""Validation of a labelled column against its allowed values (QUA-1, QUA-3)."""

from collections.abc import Sequence

from app.core.errors import ValidationFailedError


class LabelColumn:
    """Checks that every label is one of the allowed values, so a typo never counts as an error of the model."""

    def __init__(self, column: str, allowed: Sequence[str]) -> None:
        """Keep the column name and the allowed values (compared case-insensitively)."""
        self._column = column
        self._allowed = {value.lower(): value for value in allowed}

    def values(self, rows: Sequence[dict[str, str]], row_names: Sequence[str]) -> list[str]:
        """The canonical label of every row; raise ValidationFailedError listing the first unknown labels."""
        labels = [self._allowed.get(row[self._column].lower()) for row in rows]
        unknown = [
            f"{name}: '{row[self._column]}'"
            for name, row, label in zip(row_names, rows, labels, strict=True)
            if label is None
        ]
        if unknown:
            allowed = ", ".join(self._allowed.values())
            raise ValidationFailedError(f"Unknown {self._column} (allowed: {allowed}): {'; '.join(unknown[:10])}")
        return [label for label in labels if label is not None]
