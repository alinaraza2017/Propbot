"""Commands that prepare the benchmark data: `python -m evaluation.benchmark_data <command>` (QUA-1-QUA-3)."""

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from app.ai.client_format_detector import ClientFormatDetector
from app.ai.document_text_extractor import DocumentTextExtractor
from app.ai.section_splitter import SectionSplitter
from app.core.errors import PropBotError, ValidationFailedError
from app.core.settings import get_settings
from app.infrastructure.rule_config import RuleConfig
from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.benchmark_data.agreement_check import DISAGREEMENT_COLUMNS, AgreementCheck, Disagreement
from evaluation.benchmark_data.benchmark_splitter import TEST_SET, BenchmarkSplitter
from evaluation.benchmark_data.evaluation_input_builder import EvaluationInputBuilder
from evaluation.benchmark_data.label_agreement import LabelAgreement
from evaluation.benchmark_data.labelling_section_exporter import LabellingSectionExporter
from evaluation.benchmark_data.model_rfp_mapper import ModelRfpMapper
from evaluation.benchmark_data.specification_citation_check import SpecificationCitationCheck
from evaluation.benchmark_data.specification_table import SpecificationTable
from evaluation.benchmark_data.split_folder_writer import SplitFolderWriter
from evaluation.benchmark_data.verified_specification_exporter import VerifiedSpecificationExporter
from evaluation.section_exporter import SectionExporter

INVENTORY_COLUMNS = ("rfp_id", "original_file", "client_group", "is_text_based", "suspected_duplicate_or_amendment")
SPLIT_COLUMNS = ("rfp_id", "client_group", "original_file", "set", "copied_file")
DUPLICATE_MARK = "yes: duplicate"
MAP_COLUMNS = ("rfp_id", "rfp_title", "model_id", "model_name", "equipment_type", "note")
MAP_NOTE = "suggested from equipment type and title only; the team confirms"


class BenchmarkDataCli:
    """Splits the benchmark RFPs, writes the labelling sheets and checks the agreement of two labellers.

    The split and the sheets are reproducible from `inventory.csv` and the fixed seed. The
    commands never create labels: category, answer-key and rating columns stay empty.
    Supports QUA-1-QUA-3.
    """

    def __init__(self) -> None:
        """Register the commands."""
        self._commands: dict[str, Callable[[argparse.Namespace], None]] = {
            "split": self._split,
            "export-labelling-sections": self._export_labelling_sections,
            "agreement": self._agreement,
            "check-specifications": self._check_specifications,
            "export-verified-specifications": self._export_verified_specifications,
            "map-models": self._map_models,
            "build-evaluation-inputs": self._build_evaluation_inputs,
        }

    def run(self, argv: list[str]) -> int:
        """Parse `argv`, run the command and return the exit code (1 on invalid input)."""
        arguments = self._parser().parse_args(argv)
        try:
            self._commands[arguments.command](arguments)
        except (PropBotError, ValueError) as error:
            print(getattr(error, "detail", str(error)), file=sys.stderr)
            return 1
        return 0

    @staticmethod
    def _parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(prog="python -m evaluation.benchmark_data", description="Benchmark data")
        commands = parser.add_subparsers(dest="command", required=True)
        split = commands.add_parser("split", help="stratified dev/test split of the usable RFPs of inventory.csv")
        split.add_argument("--inventory", type=Path, required=True)
        split.add_argument("--raw-dir", type=Path, required=True, help="folder with the original RFP files")
        split.add_argument("--rfps-dir", type=Path, required=True, help="target folder with dev/ and test/")
        split.add_argument("--output", type=Path, required=True, help="split.csv to write")
        split.add_argument("--seed", type=int, required=True)
        split.add_argument("--dev-per-client", type=int, default=2)
        split.add_argument("--max-dev", type=int, default=7)
        split.add_argument("--min-usable", type=int, default=22, help="stop when fewer usable RFPs remain")
        sections = commands.add_parser("export-labelling-sections", help="empty labelling sheets of the test RFPs")
        sections.add_argument("--split", type=Path, required=True)
        sections.add_argument("--rfps-dir", type=Path, required=True)
        sections.add_argument("--output-dir", type=Path, required=True)
        sections.add_argument("--set", dest="set_name", default=TEST_SET)
        sections.add_argument("--start-chars", type=int, default=300)
        sections.add_argument("--full-dir", type=Path, required=True, help="folder for the full section lists")
        sections.add_argument("--max-sections", type=int, default=30, help="sample size above this many sections")
        sections.add_argument("--seed", type=int, required=True, help="seed of the section sample")
        agreement = commands.add_parser("agreement", help="percent agreement and Cohen's kappa of two labellers")
        agreement.add_argument("paths", nargs="+", type=Path, help="folders or labeller A files (…_A.csv)")
        agreement.add_argument("--key", required=True, help="column that identifies an item, e.g. section_id")
        agreement.add_argument("--label", required=True, help="column that holds the label, e.g. category")
        agreement.add_argument("--context", default="", help="column shown next to each disagreement")
        agreement.add_argument("--disagreements", type=Path, required=True, help="CSV of the items to resolve")
        check = commands.add_parser("check-specifications", help="find every drafted quotation on its datasheet page")
        check.add_argument("--specifications", type=Path, required=True)
        check.add_argument("--datasheet-dir", type=Path, required=True)
        export = commands.add_parser("export-verified-specifications", help="import file of the verified rows")
        export.add_argument("--specifications", type=Path, required=True)
        export.add_argument("--output", type=Path, required=True)
        mapping = commands.add_parser("map-models", help="suggest models for RFPs from equipment type and title")
        mapping.add_argument("--inventory", type=Path, required=True)
        mapping.add_argument("--specifications", type=Path, required=True)
        mapping.add_argument("--output", type=Path, required=True)
        inputs = commands.add_parser(
            "build-evaluation-inputs", help="answer key (QUA-2) and cases (QUA-3) from the sheets"
        )
        inputs.add_argument("--split", type=Path, required=True)
        inputs.add_argument("--checklist-dir", type=Path, required=True)
        inputs.add_argument("--cases", type=Path, required=True)
        inputs.add_argument("--specifications", type=Path, required=True)
        inputs.add_argument("--output-dir", type=Path, required=True)
        return parser

    @staticmethod
    def _split(arguments: argparse.Namespace) -> None:
        rows = BenchmarkCsv.read(arguments.inventory, INVENTORY_COLUMNS)
        usable = [
            row
            for row in rows
            if row["is_text_based"] == "true" and not row["suspected_duplicate_or_amendment"].startswith(DUPLICATE_MARK)
        ]
        if len(usable) < arguments.min_usable:
            raise ValidationFailedError(f"Only {len(usable)} usable RFPs; at least {arguments.min_usable} are needed.")
        splitter = BenchmarkSplitter(arguments.seed, arguments.dev_per_client, arguments.max_dev)
        sets = splitter.assign({row["rfp_id"]: row["client_group"] for row in usable})
        writer = SplitFolderWriter(arguments.rfps_dir)
        table = [
            (
                row["rfp_id"],
                row["client_group"],
                row["original_file"],
                sets[row["rfp_id"]],
                writer.copy(arguments.raw_dir / row["original_file"], row["rfp_id"], sets[row["rfp_id"]]).name,
            )
            for row in usable
        ]
        BenchmarkCsv.write(arguments.output, SPLIT_COLUMNS, table)
        development = sum(1 for row in table if row[3] != TEST_SET)
        print(f"{development} development and {len(table) - development} test RFPs written to {arguments.output}")

    @staticmethod
    def _export_labelling_sections(arguments: argparse.Namespace) -> None:
        settings = get_settings()
        rules = RuleConfig(settings.config_dir)
        exporter = LabellingSectionExporter(
            SectionExporter(
                DocumentTextExtractor(),
                ClientFormatDetector(rules.client_formats()),
                SectionSplitter(rules.heading_rules()),
                settings.classifier_input_chars,
            ),
            arguments.start_chars,
            arguments.max_sections,
            arguments.seed,
        )
        arguments.output_dir.mkdir(parents=True, exist_ok=True)
        arguments.full_dir.mkdir(parents=True, exist_ok=True)
        rows = [row for row in BenchmarkCsv.read(arguments.split, SPLIT_COLUMNS) if row["set"] == arguments.set_name]
        counts = [
            exporter.export(
                arguments.rfps_dir / arguments.set_name / row["copied_file"], arguments.output_dir, arguments.full_dir
            )
            for row in rows
        ]
        print(
            f"{len(rows)} labelling sheets written to {arguments.output_dir}: "
            f"{sum(on_sheet for _, on_sheet in counts)} of {sum(total for total, _ in counts)} sections to label"
        )

    @staticmethod
    def _agreement(arguments: argparse.Namespace) -> None:
        check = AgreementCheck(arguments.key, arguments.label, arguments.context)
        files_a = sorted(
            file for path in arguments.paths for file in ([path] if path.is_file() else path.glob("*_A.csv"))
        )
        if not files_a:
            raise ValidationFailedError("No labeller A files (…_A.csv) found.")
        labels_a: list[str] = []
        labels_b: list[str] = []
        disagreements: list[Disagreement] = []
        for file_a in files_a:
            file_b = check.partner_of(file_a)
            if not file_b.is_file():
                raise ValidationFailedError(f"{file_a.name}: labeller B's file {file_b.name} is missing.")
            pair = check.compare(file_a, file_b)
            labels_a += pair.labels_a
            labels_b += pair.labels_b
            disagreements += pair.disagreements
            per_file = LabelAgreement(pair.labels_a, pair.labels_b)
            print(f"{file_a.name}: {per_file.count} compared, {per_file.percent_agreement():.1f} % agreement")
        overall = LabelAgreement(labels_a, labels_b)
        BenchmarkCsv.write(arguments.disagreements, DISAGREEMENT_COLUMNS, (item.as_row() for item in disagreements))
        print(
            f"Overall: {overall.count} items labelled by both, {overall.percent_agreement():.1f} % agreement, "
            f"Cohen's kappa {overall.cohen_kappa():.3f}; {len(disagreements)} item(s) to resolve "
            f"in {arguments.disagreements}"
        )

    @staticmethod
    def _check_specifications(arguments: argparse.Namespace) -> None:
        rows = SpecificationTable.read(arguments.specifications)
        problems = SpecificationCitationCheck(arguments.datasheet_dir).problems(rows)
        if problems:
            raise ValidationFailedError("; ".join(problems))
        print(f"{len(rows)} specification rows: every quotation is on its cited datasheet page")

    @staticmethod
    def _export_verified_specifications(arguments: argparse.Namespace) -> None:
        rows = SpecificationTable.read(arguments.specifications)
        count = VerifiedSpecificationExporter().export(rows, arguments.output)
        print(f"{count} of {len(rows)} rows are verified and written to {arguments.output}")

    @staticmethod
    def _map_models(arguments: argparse.Namespace) -> None:
        inventory = BenchmarkCsv.read(arguments.inventory, ("rfp_id", "title", "equipment_type"))
        specifications = SpecificationTable.read(arguments.specifications)
        models = list({row.values["model_id"]: row.values for row in specifications}.values())
        suggestions = ModelRfpMapper().suggestions(inventory, models)
        BenchmarkCsv.write(arguments.output, MAP_COLUMNS, ((*row, MAP_NOTE) for row in suggestions))
        print(f"{len(suggestions)} suggestions written to {arguments.output}")

    @staticmethod
    def _build_evaluation_inputs(arguments: argparse.Namespace) -> None:
        arguments.output_dir.mkdir(parents=True, exist_ok=True)
        test_rfps = [
            (row["rfp_id"], row["copied_file"])
            for row in BenchmarkCsv.read(arguments.split, SPLIT_COLUMNS)
            if row["set"] == TEST_SET
        ]
        documents = EvaluationInputBuilder.answer_key(
            arguments.checklist_dir, test_rfps, arguments.output_dir / "answer_key.csv"
        )
        models = {
            row.values["model_id"]: (row.values["oem"], row.values["model_name"])
            for row in SpecificationTable.read(arguments.specifications)
        }
        cases = EvaluationInputBuilder.rating_cases(arguments.cases, models, arguments.output_dir / "qua3_cases.csv")
        print(f"{documents} answer-key documents and {cases} rated cases written to {arguments.output_dir}")
