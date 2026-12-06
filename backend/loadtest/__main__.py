"""Command line of the PER-4 load test: `python -m loadtest --org-id <uuid>`."""

import argparse
import asyncio
import csv
import json
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.api.app_container import AppContainer
from app.core.settings import get_settings
from loadtest.auth_load_test import AuthLoadTest
from loadtest.latency_report import LatencyReport
from loadtest.load_test_accounts import LoadTestAccounts
from loadtest.load_test_options import LoadTestOptions


class LoadTestCommand:
    """Creates the temporary users, runs the test, writes the results and removes the users' access (PER-4)."""

    def run(self, argv: list[str]) -> int:
        """Parse `argv`, run the test and return 0 when every endpoint met the limit."""
        arguments = self._parser().parse_args(argv)
        settings = get_settings()
        container = AppContainer(settings)
        accounts = LoadTestAccounts(container.database, container.password_hasher)
        options = LoadTestOptions(
            arguments.base_url,
            arguments.rounds,
            settings.auth_rate_limit_per_minute,
            arguments.batch_pause,
            not arguments.insecure,
        )
        report = LatencyReport(arguments.limit_ms)
        credentials = accounts.create(arguments.org_id, arguments.users)
        try:
            asyncio.run(AuthLoadTest(options, report).run(credentials))
        finally:
            accounts.deactivate(credentials)
        folder = self._write(arguments, report)
        print(json.dumps(report.summary(), indent=2))
        print(f"Results written to {folder}")
        return 0 if report.passed() else 1

    @staticmethod
    def _parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(prog="python -m loadtest", description="PER-4 authentication load test")
        parser.add_argument("--org-id", required=True, type=uuid.UUID, help="organisation the test users join")
        parser.add_argument("--base-url", default="http://localhost:8000", help="API root, e.g. https://host:8443/api")
        parser.add_argument("--users", type=int, default=20, help="concurrent signed-in users (PER-4: 20)")
        parser.add_argument("--rounds", type=int, default=10, help="token validations per user")
        parser.add_argument("--limit-ms", type=float, default=500.0, help="response-time limit (PER-4: 500 ms)")
        parser.add_argument("--batch-pause", type=float, default=61.0, help="seconds between sign-in batches")
        parser.add_argument("--insecure", action="store_true", help="accept the self-signed certificate")
        parser.add_argument("--output", type=Path, default=Path("loadtest/results"))
        return parser

    @staticmethod
    def _write(arguments: argparse.Namespace, report: LatencyReport) -> Path:
        folder = arguments.output / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        folder.mkdir(parents=True)
        run = {
            "base_url": arguments.base_url,
            "users": arguments.users,
            "rounds": arguments.rounds,
            "summary": report.summary(),
            "passed": report.passed(),
        }
        (folder / "summary.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
        with (folder / "samples.csv").open("w", newline="", encoding="utf-8") as samples_file:
            writer = csv.writer(samples_file)
            writer.writerow(["endpoint", "milliseconds", "status_code"])
            writer.writerows((s.endpoint, round(s.milliseconds, 2), s.status_code) for s in report.samples)
        return folder


if __name__ == "__main__":
    sys.exit(LoadTestCommand().run(sys.argv[1:]))
