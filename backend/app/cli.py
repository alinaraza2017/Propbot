"""Command-line entry point: `python -m app.cli <command>`."""

import argparse
import sys
from collections.abc import Callable

import httpx

from app.ai.model_downloader import ModelDownloader
from app.core.logging_setup import LoggingSetup
from app.core.settings import Settings, get_settings
from app.infrastructure.migration_runner import MigrationRunner


class PropBotCli:
    """Operational commands for deployment and administration (OPS-2, OPS-4)."""

    def __init__(self, settings: Settings) -> None:
        """Keep the settings that every command reads."""
        self._settings = settings
        self._commands: dict[str, Callable[[argparse.Namespace], int]] = {
            "migrate": self._migrate,
            "download-models": self._download_models,
            "healthcheck": self._healthcheck,
        }

    def run(self, argv: list[str]) -> int:
        """Parse `argv` and run the chosen command; return the process exit code."""
        parser = argparse.ArgumentParser(prog="python -m app.cli")
        subparsers = parser.add_subparsers(dest="command", required=True)
        subparsers.add_parser("migrate", help="apply database migrations as the owner role (OPS-4)")
        subparsers.add_parser("download-models", help="download local models into the cache volume (SI-5)")
        subparsers.add_parser("healthcheck", help="exit 1 when /health reports the API down (OPS-2)")
        arguments = parser.parse_args(argv)
        return self._commands[arguments.command](arguments)

    def _migrate(self, _: argparse.Namespace) -> int:
        MigrationRunner(self._settings.migration_database_url).upgrade()
        return 0

    def _download_models(self, _: argparse.Namespace) -> int:
        models = [self._settings.classifier_model, self._settings.reranker_model]
        ModelDownloader(models, self._settings.model_cache_dir).download()
        return 0

    def _healthcheck(self, _: argparse.Namespace) -> int:
        try:
            response = httpx.get("http://localhost:8000/health", timeout=10.0)
        except httpx.HTTPError:
            return 1
        return 0 if response.status_code == 200 else 1


if __name__ == "__main__":
    settings = get_settings()
    LoggingSetup(settings).configure()
    sys.exit(PropBotCli(settings).run(sys.argv[1:]))
