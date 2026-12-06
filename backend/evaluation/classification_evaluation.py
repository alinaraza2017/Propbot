"""QUA-1: zero-shot section classification against the team's labels."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

from app.ai.section_classifier import SectionClassifier
from app.ai.split_section import SplitSection
from app.domain.section_category import SectionCategory
from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.classification_metrics import ClassificationMetrics
from evaluation.confusion_matrix_chart import ConfusionMatrixChart
from evaluation.label_column import LabelColumn
from evaluation.results_folder import ResultsFolder
from evaluation.section_exporter import SECTION_COLUMNS

# QUA-1 targets from the approved SRS.
ACCURACY_TARGET: Final = 0.85
MACRO_F1_TARGET: Final = 0.75
CATEGORIES: Final = tuple(category.value for category in SectionCategory)


class ClassificationEvaluation:
    """Classifies the labelled sections with the production classifier and scores the result.

    Input: CSV files written by `export-sections` with the `category` column
    filled in by the team; rows without a category are skipped and counted.
    Output: accuracy, macro-F1, per-category precision/recall/F1/support, the
    confusion matrix (CSV and PNG), every prediction, and the number of sections
    and RFPs tested. Implements the QUA-1 measurement.
    """

    def __init__(self, classifier: SectionClassifier, chart: ConfusionMatrixChart) -> None:
        """Keep the classifier under test and the chart renderer."""
        self._classifier = classifier
        self._chart = chart

    def run(self, labelled_files: Sequence[Path], folder: ResultsFolder) -> dict[str, Any]:
        """Score the labelled sections, write the result files into `folder` and return the summary."""
        rows = [row for path in labelled_files for row in BenchmarkCsv.read(path, SECTION_COLUMNS)]
        labelled = [row for row in rows if row["category"]]
        names = [f"{row['rfp_file']} §{row['position']}" for row in labelled]
        expected = LabelColumn("category", CATEGORIES).values(labelled, names)
        sections = [
            SplitSection(int(row["position"]), row["heading"], row["text"], int(row["page"] or 0)) for row in labelled
        ]
        classifications = self._classifier.classify(sections)
        predicted = [classification.category.value for classification in classifications]
        metrics = ClassificationMetrics(CATEGORIES, expected, predicted)
        folder.write_csv(
            "predictions.csv",
            ("rfp_file", "position", "heading", "labelled", "predicted", "confidence", "is_correct"),
            (
                (
                    row["rfp_file"],
                    row["position"],
                    row["heading"],
                    label,
                    result.category.value,
                    round(result.confidence, 4),
                    label == result.category.value,
                )
                for row, label, result in zip(labelled, expected, classifications, strict=True)
            ),
        )
        folder.write_csv(
            "confusion_matrix.csv",
            ("labelled \\ predicted", *CATEGORIES),
            ((label, *counts) for label, counts in zip(CATEGORIES, metrics.confusion_matrix(), strict=True)),
        )
        title = f"QUA-1 section classification - confusion matrix (n = {metrics.count})"
        self._chart.save(metrics.confusion_matrix(), CATEGORIES, title, folder.file("confusion_matrix.png"))
        accuracy, macro_f1 = metrics.accuracy(), metrics.macro_f1()
        return {
            "sections_tested": metrics.count,
            "rfps_tested": len({row["rfp_file"] for row in labelled}),
            "unlabelled_rows_skipped": len(rows) - len(labelled),
            "accuracy": round(accuracy, 4),
            "macro_f1": round(macro_f1, 4),
            "per_category": self._rounded(metrics.per_label()),
            "targets": {"accuracy": ACCURACY_TARGET, "macro_f1": MACRO_F1_TARGET},
            "meets_target": accuracy >= ACCURACY_TARGET and macro_f1 >= MACRO_F1_TARGET,
        }

    @staticmethod
    def _rounded(per_label: dict[str, dict[str, float | int]]) -> dict[str, dict[str, float | int]]:
        return {label: {name: round(value, 4) for name, value in scores.items()} for label, scores in per_label.items()}
