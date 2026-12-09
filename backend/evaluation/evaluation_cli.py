"""Commands of the benchmark harness: `python -m evaluation <command>` (QUA-1, QUA-2, QUA-3)."""

import argparse
import hashlib
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.ai.client_format_detector import ClientFormatDetector
from app.ai.document_text_extractor import DocumentTextExtractor
from app.ai.section_splitter import SectionSplitter
from app.api.app_container import AppContainer
from app.core.errors import PropBotError
from app.core.settings import Settings
from app.infrastructure.rule_config import RuleConfig
from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.checklist_evaluation import ChecklistEvaluation
from evaluation.checklist_matcher import ChecklistMatcher
from evaluation.classification_evaluation import ClassificationEvaluation
from evaluation.confusion_matrix_chart import ConfusionMatrixChart
from evaluation.results_folder import ResultsFolder
from evaluation.rule_rating_evaluation import RuleRatingEvaluation
from evaluation.run_metadata import RunMetadata
from evaluation.section_exporter import SECTION_COLUMNS, SectionExporter


class EvaluationCli:
    """Exports sections for labelling and runs the QUA-1, QUA-2 and QUA-3 measurements.

    Every measurement writes a timestamped results folder with `run.json`
    (measure, start time, input files with SHA-256, models and versions, summary)
    and its tables. The harness never creates labels or results by itself.
    Supports QUA-1-QUA-3.
    """

    def __init__(self, settings: Settings) -> None:
        """Keep the settings; models are built only for the command that needs them."""
        self._settings = settings
        self._commands: dict[str, Callable[[argparse.Namespace], dict[str, Any] | None]] = {
            "export-sections": self._export_sections,
            "qua1": self._qua1,
            "qua2": self._qua2,
            "qua3": self._qua3,
        }

    def run(self, argv: list[str]) -> int:
        """Parse `argv`, run the command and return the exit code (1 on invalid input)."""
        arguments = self._parser().parse_args(argv)
        try:
            summary = self._commands[arguments.command](arguments)
        except PropBotError as error:
            print(error.detail, file=sys.stderr)
            return 1
        if summary is not None:
            print(f"Results written to {summary['folder']}")
        return 0

    @staticmethod
    def _parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(prog="python -m evaluation", description="PropBot benchmark harness")
        parser.add_argument("--results-dir", type=Path, default=Path("evaluation/results"))
        commands = parser.add_subparsers(dest="command", required=True)
        export = commands.add_parser("export-sections", help="write the sections of RFPs to a CSV for labelling")
        export.add_argument("rfp_files", nargs="+", type=Path)
        export.add_argument("--output", type=Path, required=True)
        qua1 = commands.add_parser("qua1", help="section classification accuracy, macro-F1, confusion matrix")
        qua1.add_argument("labelled_files", nargs="+", type=Path)
        qua2 = commands.add_parser("qua2", help="checklist recall and precision against answer keys")
        qua2.add_argument("--rfp-dir", type=Path, required=True)
        qua2.add_argument("--answer-key", type=Path, required=True)
        qua3 = commands.add_parser("qua3", help="agreement of rule-based FC/PC/NC ratings with labelled cases")
        qua3.add_argument("--cases", type=Path, required=True)
        qua3.add_argument("--specifications", type=Path, required=True)
        return parser

    def _export_sections(self, arguments: argparse.Namespace) -> None:
        rules = RuleConfig(self._settings.config_dir)
        exporter = SectionExporter(
            DocumentTextExtractor(),
            ClientFormatDetector(rules.client_formats()),
            SectionSplitter(rules.heading_rules()),
            self._settings.classifier_input_chars,
        )
        rows = exporter.rows(arguments.rfp_files)
        BenchmarkCsv.write(arguments.output, SECTION_COLUMNS, rows)
        print(f"{len(rows)} sections of {len(arguments.rfp_files)} RFP(s) written to {arguments.output}")

    def _qua1(self, arguments: argparse.Namespace) -> dict[str, Any]:
        evaluation = ClassificationEvaluation(AppContainer(self._settings).section_classifier, ConfusionMatrixChart())
        files = list(arguments.labelled_files)
        return self._measure("QUA-1", files, lambda folder: evaluation.run(files, folder), arguments)

    def _qua2(self, arguments: argparse.Namespace) -> dict[str, Any]:
        container = AppContainer(self._settings)
        evaluation = ChecklistEvaluation(
            container.rfp_pipeline, container.build_checklist_extractor(), ChecklistMatcher()
        )
        inputs = [arguments.answer_key, *sorted(arguments.rfp_dir.glob("*.*"))]
        return self._measure(
            "QUA-2",
            inputs,
            lambda folder: evaluation.run(arguments.rfp_dir, arguments.answer_key, folder),
            arguments,
        )

    def _qua3(self, arguments: argparse.Namespace) -> dict[str, Any]:
        container = AppContainer(self._settings)
        evaluation = RuleRatingEvaluation(
            container.constraint_parser, container.unit_table, self._settings.pc_tolerance, ConfusionMatrixChart()
        )
        inputs = [arguments.cases, arguments.specifications]
        return self._measure(
            "QUA-3",
            inputs,
            lambda folder: evaluation.run(arguments.cases, arguments.specifications, folder),
            arguments,
        )

    def _measure(
        self,
        measure: str,
        inputs: list[Path],
        evaluate: Callable[[ResultsFolder], dict[str, Any]],
        arguments: argparse.Namespace,
    ) -> dict[str, Any]:
        started_at = datetime.now(UTC)
        folder = ResultsFolder(arguments.results_dir, measure.lower().replace("-", ""), started_at)
        summary = evaluate(folder)
        folder.write_json(
            "run.json",
            {
                "measure": measure,
                "started_at": started_at.isoformat(),
                "finished_at": datetime.now(UTC).isoformat(),
                "inputs": {path.name: self._sha256(path) for path in inputs if path.is_file()},
                "metadata": RunMetadata(self._settings).describe(),
                "summary": summary,
            },
        )
        return {"folder": folder.path, **summary}

    @staticmethod
    def _sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()
