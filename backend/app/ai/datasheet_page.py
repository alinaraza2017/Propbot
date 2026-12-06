"""One page of an OEM datasheet (D10)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DatasheetPage:
    """Page number, plain text and the rows of the tables found on the page. Implements FR-3.2, FR-3.9."""

    number: int
    text: str
    table_rows: tuple[tuple[str, ...], ...]
