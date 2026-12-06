"""Statistics of the PER-4 load test."""

from loadtest.latency_report import LatencyReport
from loadtest.latency_sample import LatencySample


def test_endpoint_passes_only_when_every_request_succeeds_within_the_limit_per_4():
    """PER-4: the verdict uses the slowest request and counts any non-200 answer as a failure."""
    report = LatencyReport(500.0)
    for milliseconds in (100.0, 200.0, 300.0):
        report.add(LatencySample("GET /auth/me", milliseconds, 200))
    report.add(LatencySample("POST /auth/login", 120.0, 200))
    report.add(LatencySample("POST /auth/login", 90.0, 429))
    summary = report.summary()
    assert summary["GET /auth/me"] == {
        "requests": 3,
        "failures": 0,
        "mean_ms": 200.0,
        "median_ms": 200.0,
        "p95_ms": 300.0,
        "max_ms": 300.0,
        "limit_ms": 500.0,
        "passed": True,
    }
    assert summary["POST /auth/login"]["failures"] == 1
    assert not report.passed()


def test_slow_request_fails_the_endpoint_per_4():
    """PER-4: one response slower than 500 ms fails the endpoint."""
    report = LatencyReport(500.0)
    report.add(LatencySample("GET /auth/me", 501.0, 200))
    assert not report.passed()
