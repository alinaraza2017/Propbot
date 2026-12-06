"""Comparison key of a submission document name (FR-2.1, QUA-2)."""

import re
from typing import Final

_NAME_NOISE: Final = re.compile(r"[^a-z0-9]+")


class DocumentName:
    """Normalises document names so that the same document is recognised however it is written.

    The key is the lower-case name with every run of characters other than
    letters and digits replaced by one space ("Bid Security (Form-3)" ->
    "bid security form 3"). Used to merge checklist items (FR-2.1) and to match
    extracted items with the answer key (QUA-2).
    """

    @staticmethod
    def key(name: str) -> str:
        """The normalised comparison key of `name`; empty when the name has no letters or digits."""
        return _NAME_NOISE.sub(" ", name.lower()).strip()
