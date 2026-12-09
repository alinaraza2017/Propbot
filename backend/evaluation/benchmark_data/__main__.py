"""Entry point of the benchmark data preparation: `python -m evaluation.benchmark_data <command>`."""

import sys

from evaluation.benchmark_data.benchmark_data_cli import BenchmarkDataCli

if __name__ == "__main__":
    sys.exit(BenchmarkDataCli().run(sys.argv[1:]))
