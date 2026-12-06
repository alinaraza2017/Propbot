"""QUA-3: rule-based FC/PC/NC ratings against the team's labelled cases."""

from pathlib import Path
from typing import Any, Final

from app.core.errors import ValidationFailedError
from app.domain.constraint_parser import ConstraintParser
from app.domain.rating import Rating
from app.domain.spec_source import SpecSource
from app.domain.specification import Specification
from app.domain.unit_table import UnitTable
from app.infrastructure.specification_file_reader import SpecificationFileReader
from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.classification_metrics import ClassificationMetrics
from evaluation.confusion_matrix_chart import ConfusionMatrixChart
from evaluation.label_column import LabelColumn
from evaluation.results_folder import ResultsFolder

# QUA-3 target from the approved SRS.
AGREEMENT_TARGET: Final = 0.90
CASE_COLUMNS: Final = ("case_id", "requirement_text", "vendor", "model_number", "expected_rating")
RATINGS: Final = tuple(rating.value for rating in Rating)


class RuleRatingEvaluation:
    """Parses each labelled requirement into a constraint and rates it against the given specification.

    This is the same path as a compliance run: ConstraintParser (D7) at
    extraction, then Constraint.evaluate (FR-3.3) with the configured tolerance.
    The specification comes from a file in the import format, so it is
    "correct specification data" (LI-9). A requirement the parser cannot turn
    into a constraint is not rule-evaluated; such cases are listed and counted
    separately and are not part of the agreement. Implements the QUA-3 measurement.
    """

    def __init__(
        self, parser: ConstraintParser, unit_table: UnitTable, tolerance: float, chart: ConfusionMatrixChart
    ) -> None:
        """Keep the production rule components and the PC tolerance."""
        self._parser = parser
        self._unit_table = unit_table
        self._tolerance = tolerance
        self._chart = chart

    def run(self, cases_path: Path, specification_path: Path, folder: ResultsFolder) -> dict[str, Any]:
        """Rate every case, write the result files into `folder` and return the summary."""
        specifications = self._specifications(specification_path)
        cases = BenchmarkCsv.read(cases_path, CASE_COLUMNS)
        expected = LabelColumn("expected_rating", RATINGS).values(cases, [case["case_id"] for case in cases])
        results = [self._rate(case, specifications) for case in cases]
        evaluated = [(label, result) for label, result in zip(expected, results, strict=True) if result is not None]
        metrics = ClassificationMetrics(RATINGS, [label for label, _ in evaluated], [r["rating"] for _, r in evaluated])
        folder.write_csv(
            "cases.csv",
            ("case_id", "requirement_text", "model", "constraint", "expected", "predicted", "is_match", "reason"),
            (self._case_row(case, label, result) for case, label, result in zip(cases, expected, results, strict=True)),
        )
        folder.write_csv(
            "confusion_matrix.csv",
            ("expected \\ predicted", *RATINGS),
            ((label, *counts) for label, counts in zip(RATINGS, metrics.confusion_matrix(), strict=True)),
        )
        title = f"QUA-3 rule-based ratings - confusion matrix (n = {metrics.count})"
        self._chart.save(metrics.confusion_matrix(), RATINGS, title, folder.file("confusion_matrix.png"))
        agreement = metrics.accuracy()
        return {
            "cases_total": len(cases),
            "rule_evaluated": metrics.count,
            "not_parsed_as_constraint": [
                case["case_id"] for case, result in zip(cases, results, strict=True) if result is None
            ],
            "agreement": round(agreement, 4),
            "per_rating": {label: {k: round(v, 4) for k, v in s.items()} for label, s in metrics.per_label().items()},
            "pc_tolerance": self._tolerance,
            "target": AGREEMENT_TARGET,
            "meets_target": bool(metrics.count) and agreement >= AGREEMENT_TARGET,
        }

    def _specifications(self, path: Path) -> dict[tuple[str, str], Specification]:
        return {
            (record.vendor.lower(), record.model_number.lower()): Specification(
                SpecSource.DATABASE, record.database_parameters(self._unit_table)
            )
            for record in SpecificationFileReader().read(path)
        }

    def _rate(
        self, case: dict[str, str], specifications: dict[tuple[str, str], Specification]
    ) -> dict[str, str] | None:
        specification = specifications.get((case["vendor"].lower(), case["model_number"].lower()))
        if specification is None:
            raise ValidationFailedError(
                f"Case {case['case_id']}: no specification for {case['vendor']} {case['model_number']}."
            )
        constraint = self._parser.parse(case["requirement_text"])
        if constraint is None:
            return None
        outcome = constraint.evaluate(specification, self._unit_table, self._tolerance)
        return {"rating": outcome.rating.value, "reason": outcome.reason, "constraint": constraint.describe()}

    @staticmethod
    def _case_row(case: dict[str, str], expected: str, result: dict[str, str] | None) -> tuple[object, ...]:
        model = f"{case['vendor']} {case['model_number']}"
        if result is None:
            return (
                case["case_id"],
                case["requirement_text"],
                model,
                "",
                expected,
                "",
                "",
                "not parsed as a constraint",
            )
        is_match = result["rating"] == expected
        return (
            case["case_id"],
            case["requirement_text"],
            model,
            result["constraint"],
            expected,
            result["rating"],
            is_match,
            result["reason"],
        )
