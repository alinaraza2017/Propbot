"""Response-time statistics of the PER-4 load test."""

import statistics
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class LatencySample:
    """One measured request."""

    endpoint: str
    milliseconds: float
    status_code: int


class LatencyReport:
    """Collects samples and summarises them per endpoint against the response-time limit (PER-4)."""

    def __init__(self, limit_milliseconds: float) -> None:
        """Keep the limit every endpoint is judged against."""
        self._limit = limit_milliseconds
        self._samples: list[LatencySample] = []

    @property
    def samples(self) -> list[LatencySample]:
        """Every sample in the order it was recorded."""
        return list(self._samples)

    def add(self, sample: LatencySample) -> None:
        """Record one request."""
        self._samples.append(sample)

    def summary(self) -> dict[str, dict[str, float | int | bool]]:
        """Per endpoint: request count, failures, mean, median, 95th percentile, maximum and the verdict.

        An endpoint passes when no request failed and its maximum time is within the limit.
        """
        by_endpoint: dict[str, list[LatencySample]] = defaultdict(list)
        for sample in self._samples:
            by_endpoint[sample.endpoint].append(sample)
        return {endpoint: self._summarise(samples) for endpoint, samples in by_endpoint.items()}

    def passed(self) -> bool:
        """True when every endpoint passed."""
        return all(endpoint["passed"] for endpoint in self.summary().values())

    def _summarise(self, samples: list[LatencySample]) -> dict[str, float | int | bool]:
        times = sorted(sample.milliseconds for sample in samples)
        failures = sum(1 for sample in samples if sample.status_code != 200)
        percentile_95 = times[min(len(times) - 1, round(0.95 * (len(times) - 1)))]
        return {
            "requests": len(times),
            "failures": failures,
            "mean_ms": round(statistics.fmean(times), 1),
            "median_ms": round(statistics.median(times), 1),
            "p95_ms": round(percentile_95, 1),
            "max_ms": round(times[-1], 1),
            "limit_ms": self._limit,
            "passed": failures == 0 and times[-1] <= self._limit,
        }
