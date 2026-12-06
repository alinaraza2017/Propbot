"""Parsing rules of one telecom client (FR-1.6, D2)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ClientFormat:
    """Client name, the strings that identify its RFPs and its extra heading patterns. Implements FR-1.6."""

    name: str
    detection_strings: tuple[str, ...]
    heading_patterns: tuple[str, ...]
