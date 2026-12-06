"""PNG heatmap of a confusion matrix, drawn with PyMuPDF (QUA-1, QUA-3)."""

from collections.abc import Sequence
from pathlib import Path
from typing import Final

import fitz

# Single-hue blue ramp, light -> dark (sequential encoding of the row share).
_RAMP: Final = (
    "#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced",
    "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e",
)  # fmt: skip
_EMPTY: Final = "#f3f3f3"
_INK: Final = "#1f1f1f"
_INK_ON_DARK: Final = "#ffffff"
_MUTED: Final = "#5f5f5f"
_DARK_FROM: Final = 6
_CELL: Final = 72.0
_GAP: Final = 2.0
_LEFT: Final = 120.0
_TOP: Final = 78.0
_MARGIN: Final = 24.0
_DPI: Final = 200


class ConfusionMatrixChart:
    """Draws rows = labelled class, columns = predicted class; each cell shows its count and row share.

    Cell colour encodes the share of the row (how the labelled sections of a
    class were predicted), so classes with different sizes are comparable; the
    count is printed in every cell and the CSV next to the PNG holds the same
    numbers. Supports the QUA-1 and QUA-3 reports.
    """

    def save(self, matrix: Sequence[Sequence[int]], labels: Sequence[str], title: str, path: Path) -> None:
        """Render the matrix with `title` and write it as a PNG to `path`."""
        size = len(labels)
        width = _LEFT + size * _CELL + _MARGIN
        height = _TOP + size * _CELL + _MARGIN + 18
        document = fitz.open()
        page = document.new_page(width=width, height=height)
        page.insert_text((_MARGIN, 26), title, fontsize=12, fontname="hebo", color=self._rgb(_INK))
        page.insert_text((_LEFT, 48), "Predicted", fontsize=9, fontname="helv", color=self._rgb(_MUTED))
        page.insert_text((_MARGIN, _TOP - 8), "Labelled", fontsize=9, fontname="helv", color=self._rgb(_MUTED))
        for column, label in enumerate(labels):
            self._text(page, fitz.Rect(self._x(column), 54, self._x(column) + _CELL, _TOP - 4), label, _INK, 8)
        for row, label in enumerate(labels):
            label_box = fitz.Rect(_MARGIN, self._y(row) + _CELL / 2 - 7, _LEFT - 8, self._y(row) + _CELL / 2 + 9)
            self._text(page, label_box, label, _INK, 8, align=fitz.TEXT_ALIGN_RIGHT)
            total = sum(matrix[row])
            for column in range(size):
                self._cell(page, row, column, matrix[row][column], total)
        document[0].get_pixmap(dpi=_DPI).save(str(path))
        document.close()

    def _cell(self, page: fitz.Page, row: int, column: int, count: int, row_total: int) -> None:
        share = count / row_total if row_total else 0.0
        step = min(len(_RAMP) - 1, int(share * len(_RAMP))) if count else -1
        fill = _RAMP[step] if count else _EMPTY
        ink = _INK_ON_DARK if step >= _DARK_FROM else _INK
        box = fitz.Rect(self._x(column), self._y(row), self._x(column) + _CELL - _GAP, self._y(row) + _CELL - _GAP)
        page.draw_rect(box, color=None, fill=self._rgb(fill))
        middle = box.y0 + box.height / 2
        self._text(page, fitz.Rect(box.x0, middle - 20, box.x1, middle + 4), str(count), ink, 12)
        self._text(page, fitz.Rect(box.x0, middle + 4, box.x1, middle + 20), f"{share:.0%}", ink, 7)

    @staticmethod
    def _text(page: fitz.Page, box: fitz.Rect, text: str, ink: str, size: float, align: int = 1) -> None:
        page.insert_textbox(
            box, text, fontsize=size, fontname="helv", color=ConfusionMatrixChart._rgb(ink), align=align
        )

    @staticmethod
    def _x(column: int) -> float:
        return _LEFT + column * _CELL

    @staticmethod
    def _y(row: int) -> float:
        return _TOP + row * _CELL

    @staticmethod
    def _rgb(hex_colour: str) -> tuple[float, float, float]:
        return tuple(int(hex_colour[index : index + 2], 16) / 255 for index in (1, 3, 5))
