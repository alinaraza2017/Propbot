"""Matching rule between extracted checklist items and the answer key (QUA-2)."""

from collections.abc import Sequence
from typing import Final

from app.domain.document_name import DocumentName
from evaluation.checklist_match import ChecklistMatch

ALTERNATIVE_SEPARATOR: Final = "|"


class ChecklistMatcher:
    """Matches extracted document names with answer-key entries by normalised name.

    Rule: an extracted item matches an answer-key entry when DocumentName.key()
    of the item equals the key of the entry or of one of its alternatives
    (an entry may list several accepted names separated by "|"). Each entry and
    each item is used at most once, in answer-key order. Implements QUA-2.
    """

    def match(self, answer_key: Sequence[str], extracted: Sequence[str]) -> ChecklistMatch:
        """Compare the answer-key entries of one RFP with the names extracted from it."""
        unused = {index: DocumentName.key(name) for index, name in enumerate(extracted)}
        matched: list[tuple[str, str]] = []
        missed: list[str] = []
        for entry in answer_key:
            accepted = {DocumentName.key(name) for name in entry.split(ALTERNATIVE_SEPARATOR)} - {""}
            index = next((index for index, key in unused.items() if key in accepted), None)
            if index is None:
                missed.append(entry)
            else:
                matched.append((entry, extracted[index]))
                del unused[index]
        return ChecklistMatch(matched, missed, [extracted[index] for index in unused])
