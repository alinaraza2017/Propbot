"""Bid closing date and time extraction (FR-1.9, D12)."""

import re
from datetime import datetime
from typing import Final
from zoneinfo import ZoneInfo

from dateutil import parser as date_parser

from app.ai.closing_date_candidate import ClosingDateCandidate
from app.ai.closing_date_rules import ClosingDateRules
from app.ai.entity_extractor import EntityExtractor

_MONTH: Final = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATE: Final = re.compile(
    rf"\b(?:\d{{1,2}}[/.\-]\d{{1,2}}[/.\-]\d{{2,4}}"
    rf"|\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH},?\s+\d{{4}}"
    rf"|{_MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}"
    rf"|\d{{4}}-\d{{2}}-\d{{2}})",
    re.IGNORECASE,
)
_TIME: Final = re.compile(r"\b\d{1,2}(?:[:.]\d{2})\s*(?:[ap]\.?m\.?|hrs|hours)?|\b\d{1,2}\s*[ap]\.?m\.?", re.IGNORECASE)
_YEAR: Final = re.compile(r"\b\d{4}\b")


class ClosingDateExtractor:
    """Looks for a date (and time) shortly after a closing-date phrase.

    Dates are found with patterns and spaCy DATE/TIME entities, then read with
    python-dateutil (day first, as written in Pakistani tenders, configurable)
    in the local time zone. The engineer confirms or corrects the result on W-08;
    when nothing is found the date is entered manually. Implements FR-1.9 (D12).
    """

    def __init__(
        self, entity_extractor: EntityExtractor, rules: ClosingDateRules, is_day_first: bool, timezone: str
    ) -> None:
        """Compile the keyword pattern and keep the parsing options."""
        self._entity_extractor = entity_extractor
        self._window_chars = rules.window_chars
        self._keywords = re.compile(
            "|".join(re.escape(keyword) for keyword in sorted(rules.keywords, key=len, reverse=True)), re.IGNORECASE
        )
        self._is_day_first = is_day_first
        self._timezone = ZoneInfo(timezone)

    def extract(self, text: str) -> list[ClosingDateCandidate]:
        """Distinct candidates in document order (empty when none is found). Implements FR-1.9."""
        candidates: dict[datetime, ClosingDateCandidate] = {}
        for keyword in self._keywords.finditer(text):
            window = text[keyword.start() : keyword.end() + self._window_chars]
            for expression in self._date_expressions(window):
                value = self._parse(expression, window)
                if value is not None:
                    source = self._source(text, keyword.start(), keyword.start() + window.find(expression))
                    candidates.setdefault(value, ClosingDateCandidate(value, source))
        return list(candidates.values())

    @staticmethod
    def _source(text: str, keyword_start: int, date_start: int) -> str:
        # Quote whole lines, from the keyword's line to the end of the date's line, so the engineer
        # sees the sentence the date was read from and not the next heading.
        line_start = text.rfind("\n", 0, keyword_start) + 1
        line_end = text.find("\n", date_start)
        return " ".join(text[line_start : line_end if line_end >= 0 else len(text)].split())

    def _date_expressions(self, window: str) -> list[str]:
        found = [match.group(0) for match in _DATE.finditer(window)]
        found += [
            expression for expression in self._entity_extractor.date_expressions(window) if _YEAR.search(expression)
        ]
        return list(dict.fromkeys(found))

    def _parse(self, expression: str, window: str) -> datetime | None:
        time_match = _TIME.search(window.replace(expression, " "))
        written = f"{expression} {time_match.group(0)}" if time_match else expression
        try:
            parsed = date_parser.parse(written, dayfirst=self._is_day_first, fuzzy=True)
        except (ValueError, OverflowError):
            return None
        return parsed.replace(tzinfo=self._timezone) if parsed.tzinfo is None else parsed
