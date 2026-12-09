"""Words that signal one delivery scope (FR-1.5)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ScopeCues:
    """Verb lemmas (counted when they govern an object) and keyword phrases of one scope. Implements FR-1.5."""

    verbs: frozenset[str]
    phrases: tuple[str, ...]
