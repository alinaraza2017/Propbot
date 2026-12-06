"""One measured request of the PER-4 load test."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LatencySample:
    """One measured request."""

    endpoint: str
    milliseconds: float
    status_code: int
