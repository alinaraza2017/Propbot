"""Builds the input files of `qua2` and `qua3` from the team's labelling sheets."""

from collections.abc import Sequence
from pathlib import Path
from typing import Final

from app.core.errors import ValidationFailedError
from evaluation.benchmark_csv import BenchmarkCsv

ANSWER_KEY_COLUMNS: Final = ("rfp_file", "document_name")
CASE_COLUMNS: Final = ("case_id", "rfp_id", "requirement_text", "model_id", "expected_rating", "labeller_note")
QUA3_COLUMNS: Final = ("case_id", "requirement_text", "vendor", "model_number", "expected_rating")


class EvaluationInputBuilder:
    """Turns the checklist sheets and the case sheet into the files the harness reads.

    Rows the team has not filled in (empty document name, empty expected rating) are left out, so a
    partly labelled set can already be measured. Nothing is generated: every value comes from the
    sheets. Supports QUA-2 and QUA-3.
    """

    @staticmethod
    def answer_key(checklist_dir: Path, rfps: Sequence[tuple[str, str]], output: Path) -> int:
        """Write `rfp_file, document_name` for every (rfp_id, copied file) and return the number of documents."""
        rows = []
        for rfp_id, copied_file in rfps:
            sheet = checklist_dir / f"{rfp_id}_checklist.csv"
            if sheet.is_file():
                names = [row["document_name"] for row in BenchmarkCsv.read(sheet, ("document_name",))]
                rows += [(copied_file, name) for name in names if name]
        BenchmarkCsv.write(output, ANSWER_KEY_COLUMNS, rows)
        return len(rows)

    @staticmethod
    def rating_cases(cases: Path, models: dict[str, tuple[str, str]], output: Path) -> int:
        """Write the QUA-3 cases with vendor and model number; raise ValidationFailedError for an unknown model_id."""
        rows = []
        for case in BenchmarkCsv.read(cases, CASE_COLUMNS):
            if not case["expected_rating"]:
                continue
            if case["model_id"] not in models:
                raise ValidationFailedError(
                    f"Case {case['case_id']}: model_id '{case['model_id']}' is not in the specifications."
                )
            vendor, model_number = models[case["model_id"]]
            rows.append((case["case_id"], case["requirement_text"], vendor, model_number, case["expected_rating"]))
        BenchmarkCsv.write(output, QUA3_COLUMNS, rows)
        return len(rows)
