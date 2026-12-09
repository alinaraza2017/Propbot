"""Measures and runners of the benchmark harness (QUA-1, QUA-2, QUA-3).

The labels here are synthetic test fixtures for checking the arithmetic, not benchmark data.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.errors import ValidationFailedError
from app.domain.constraint_parser import ConstraintParser
from app.infrastructure.rule_config import RuleConfig
from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.checklist_matcher import ChecklistMatcher
from evaluation.classification_evaluation import ClassificationEvaluation
from evaluation.classification_metrics import ClassificationMetrics
from evaluation.confusion_matrix_chart import ConfusionMatrixChart
from evaluation.results_folder import ResultsFolder
from evaluation.rule_rating_evaluation import RuleRatingEvaluation
from evaluation.section_exporter import SECTION_COLUMNS
from tests.fakes.fake_section_classifier import FakeSectionClassifier

CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"
PNG_SIGNATURE = b"\x89PNG"


def test_accuracy_per_class_recall_and_macro_f1_qua_1():
    """QUA-1: accuracy, per-category recall and macro-F1 follow the standard definitions."""
    metrics = ClassificationMetrics(
        ("a", "b", "c"),
        expected=["a", "a", "a", "b", "b", "c"],
        predicted=["a", "a", "b", "b", "c", "c"],
    )
    scores = metrics.per_label()
    assert metrics.accuracy() == pytest.approx(4 / 6)
    assert scores["a"]["recall"] == pytest.approx(2 / 3)
    assert scores["a"]["precision"] == pytest.approx(1.0)
    assert scores["b"]["f1"] == pytest.approx(0.5)
    assert metrics.macro_f1() == pytest.approx((0.8 + 0.5 + 2 / 3) / 3)
    assert metrics.confusion_matrix() == [[2, 1, 0], [0, 1, 1], [0, 0, 1]]


def test_label_absent_from_labels_and_predictions_is_left_out_of_macro_f1_qua_1():
    """QUA-1: a category that never occurs does not pull macro-F1 down (documented rule)."""
    metrics = ClassificationMetrics(("a", "b", "c"), ["a", "b"], ["a", "b"])
    assert metrics.macro_f1() == pytest.approx(1.0)


def test_checklist_names_match_after_normalisation_one_to_one_qua_2():
    """QUA-2: case and punctuation are ignored, "|" lists accepted names, each item is used once."""
    match = ChecklistMatcher().match(
        ["Bid Security (Form-3)", "Company profile|Corporate profile", "Tax certificate"],
        ["bid security form 3", "Corporate Profile", "Corporate profile", "Brochure"],
    )
    assert match.matched == [
        ("Bid Security (Form-3)", "bid security form 3"),
        ("Company profile|Corporate profile", "Corporate Profile"),
    ]
    assert match.missed == ["Tax certificate"]
    assert match.extra == ["Corporate profile", "Brochure"]
    assert (match.recall, match.precision) == (pytest.approx(2 / 3), pytest.approx(0.5))


def test_classification_run_writes_tables_chart_and_counts_qua_1(tmp_path):
    """QUA-1: the run reports sections tested, skips unlabelled rows and writes CSV and PNG outputs."""
    labelled = tmp_path / "labelled.csv"
    BenchmarkCsv.write(
        labelled,
        SECTION_COLUMNS,
        [
            ("rfp1.pdf", 1, 1, "Technical requirements", "text", "Technical"),
            ("rfp1.pdf", 2, 2, "Legal terms", "text", "legal"),
            ("rfp1.pdf", 3, 2, "Payment schedule", "text", "financial"),
            ("rfp2.pdf", 1, 1, "Introduction", "text", ""),
        ],
    )
    folder = ResultsFolder(tmp_path / "results", "qua1")
    summary = ClassificationEvaluation(FakeSectionClassifier(), ConfusionMatrixChart()).run([labelled], folder)
    assert (summary["sections_tested"], summary["rfps_tested"], summary["unlabelled_rows_skipped"]) == (3, 1, 1)
    assert summary["accuracy"] == pytest.approx(2 / 3, abs=1e-4)
    assert summary["per_category"]["financial"]["recall"] == 0.0
    assert (folder.file("confusion_matrix.png").read_bytes()[:4]) == PNG_SIGNATURE
    assert len(BenchmarkCsv.read(folder.file("predictions.csv"), ("labelled", "predicted"))) == 3


def test_unknown_label_is_refused_instead_of_counted_as_error_qua_1(tmp_path):
    """QUA-1: a typo in the category column stops the run with the row named."""
    labelled = tmp_path / "labelled.csv"
    BenchmarkCsv.write(labelled, SECTION_COLUMNS, [("rfp1.pdf", 4, 1, "Scope", "text", "tecnical")])
    with pytest.raises(ValidationFailedError, match="rfp1.pdf §4"):
        ClassificationEvaluation(FakeSectionClassifier(), ConfusionMatrixChart()).run(
            [labelled], ResultsFolder(tmp_path / "results", "qua1")
        )


def test_rule_ratings_are_compared_with_labelled_cases_qua_3(tmp_path):
    """QUA-3: cases are rated through ConstraintParser and Constraint.evaluate; unparsed cases are listed apart."""
    specifications = tmp_path / "specs.json"
    specifications.write_text(
        json.dumps(
            [
                {
                    "vendor": "Vendor",
                    "model_number": "S1",
                    "category": "switch",
                    "parameters": [{"label": "switching capacity", "value": 460, "unit": "Gbps"}],
                }
            ]
        ),
        encoding="utf-8",
    )
    cases = tmp_path / "cases.csv"
    BenchmarkCsv.write(
        cases,
        ("case_id", "requirement_text", "vendor", "model_number", "expected_rating"),
        [
            ("c1", "The switch shall provide a switching capacity of at least 480 Gbps.", "Vendor", "S1", "PC"),
            ("c2", "The switch shall provide a switching capacity of at least 400 Gbps.", "Vendor", "S1", "NC"),
            ("c3", "The vendor shall assign a named account manager.", "vendor", "s1", "fc"),
        ],
    )
    rules = RuleConfig(CONFIG_DIR)
    units = rules.unit_table()
    folder = ResultsFolder(tmp_path / "results", "qua3")
    evaluation = RuleRatingEvaluation(
        ConstraintParser(units, rules.constraint_rules()), units, 0.10, ConfusionMatrixChart()
    )
    summary = evaluation.run(cases, specifications, folder)
    assert (summary["cases_total"], summary["rule_evaluated"]) == (3, 2)
    assert summary["not_parsed_as_constraint"] == ["c3"]
    assert summary["agreement"] == 0.5
    assert not summary["meets_target"]
    assert folder.file("confusion_matrix.png").read_bytes()[:4] == PNG_SIGNATURE


def test_results_folder_is_timestamped_and_never_reused_qua_1(tmp_path):
    """QUA-1-QUA-3: every run gets its own timestamped folder."""
    first = ResultsFolder(tmp_path, "qua1")
    assert first.path.name.endswith("-qua1")
    with pytest.raises(FileExistsError):
        ResultsFolder(tmp_path, "qua1", started_at=_parse_stamp(first.path.name))


def _parse_stamp(name: str) -> datetime:
    return datetime.strptime(name.split("-")[0], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
