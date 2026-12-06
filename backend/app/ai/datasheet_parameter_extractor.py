"""Rule-based extraction of specification parameters from a datasheet (D10)."""

import re
from collections.abc import Iterator, Sequence
from typing import Final

from app.ai.datasheet_page import DatasheetPage
from app.ai.datasheet_reader import DatasheetReader
from app.ai.extracted_parameter import ExtractedParameter
from app.domain.constraint import OPTIONAL_WORDS
from app.domain.specification import Specification
from app.domain.unit_table import UnitTable

_NUMBER: Final = r"(?P<value>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
_LABEL_VALUE_LINE: Final = re.compile(r"^\s*(?P<label>[A-Za-z][^:]{0,59}?)\s*:\s*(?P<value>\S.{0,119}?)\s*$")
_MAX_LABEL_WORDS: Final = 8
_MAX_VALUE_CHARS: Final = 120


class DatasheetParameterExtractor:
    """Reads "parameter | value" table rows and "parameter: value unit" lines into a parameter table.

    A value that is exactly a number with a known unit is converted and marked
    confident; any other value is kept as text and marked "needs review". Every
    parameter still has to be confirmed by the engineer on W-13. Implements FR-3.2.
    """

    def __init__(self, reader: DatasheetReader, unit_table: UnitTable) -> None:
        """Keep the PDF reader and compile the "number + unit" pattern from the unit table."""
        self._reader = reader
        self._unit_table = unit_table
        self._number_with_unit = re.compile(rf"^{_NUMBER}\s*(?P<unit>{unit_table.alias_pattern})$", re.IGNORECASE)

    def extract(self, content: bytes) -> dict[str, ExtractedParameter]:
        """Parameters of a datasheet PDF by key (extractFromDatasheet). Implements FR-3.2."""
        return self.extract_pages(self._reader.read(content))

    def extract_pages(self, pages: Sequence[DatasheetPage]) -> dict[str, ExtractedParameter]:
        """Parameters of already read pages by key, the first occurrence of each label winning."""
        parameters: dict[str, ExtractedParameter] = {}
        for label, value, page in self._candidates(pages):
            key = Specification.parameter_key(label)
            if key and key not in parameters and self._is_plausible(label, value):
                parameters[key] = self._parameter(label, value, page)
        return parameters

    @staticmethod
    def _candidates(pages: Sequence[DatasheetPage]) -> Iterator[tuple[str, str, int]]:
        # Table rows come first: they are the most reliable layout of a datasheet.
        for page in pages:
            for row in page.table_rows:
                cells = [cell for cell in row if cell]
                if len(cells) >= 2:
                    yield cells[0], cells[1], page.number
        for page in pages:
            for line in page.text.splitlines():
                match = _LABEL_VALUE_LINE.match(line)
                if match:
                    yield match.group("label"), match.group("value"), page.number

    @staticmethod
    def _is_plausible(label: str, value: str) -> bool:
        return len(label.split()) <= _MAX_LABEL_WORDS and 0 < len(value) <= _MAX_VALUE_CHARS

    def _parameter(self, label: str, value: str, page: int) -> ExtractedParameter:
        is_optional = any(word in value.lower() for word in OPTIONAL_WORDS)
        match = self._number_with_unit.match(value.strip())
        if match is None:
            return ExtractedParameter(label.strip(), value.strip(), None, page, False, is_optional)
        unit = self._unit_table.unit_of(match.group("unit"))
        number = float(match.group("value").replace(",", ""))
        return ExtractedParameter(label.strip(), number, unit.symbol, page, True, is_optional)
