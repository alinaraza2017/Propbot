"""Entry point of the benchmark harness: `python -m evaluation <command>`."""

import sys

from app.core.logging_setup import LoggingSetup
from app.core.settings import get_settings
from evaluation.evaluation_cli import EvaluationCli

if __name__ == "__main__":
    settings = get_settings()
    LoggingSetup(settings).configure()
    sys.exit(EvaluationCli(settings).run(sys.argv[1:]))
