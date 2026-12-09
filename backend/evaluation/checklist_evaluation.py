"""QUA-2: submission checklist extraction against the team's answer keys."""

from collections import defaultdict
from pathlib import Path
from typing import Any, Final

from app.ai.checklist_extractor import ChecklistExtractor
from app.ai.checklist_section import ChecklistSection
from app.ai.rfp_analysis_pipeline import RfpAnalysisPipeline
from app.core.errors import ValidationFailedError
from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.checklist_match import ChecklistMatch
from evaluation.checklist_matcher import ChecklistMatcher
from evaluation.results_folder import ResultsFolder
from evaluation.section_exporter import SectionExporter

# QUA-2 targets from the approved SRS (per benchmark RFP).
RECALL_TARGET: Final = 0.90
PRECISION_TARGET: Final = 0.80
ANSWER_KEY_COLUMNS: Final = ("rfp_file", "document_name")


class ChecklistEvaluation:
    """Runs parsing stage 1 and the production checklist extractor on every RFP of the answer key.

    The extractor reads the sections with the classifier's categories, exactly
    as after an upload without re-labelling. Each RFP's items are compared with
    its answer key by ChecklistMatcher. Reports recall and precision per RFP,
    their means, the pooled (micro) values, the number of RFPs meeting the
    targets and the OpenAI tokens used. Implements the QUA-2 measurement.
    """

    def __init__(self, pipeline: RfpAnalysisPipeline, extractor: ChecklistExtractor, matcher: ChecklistMatcher) -> None:
        """Keep the production pipeline, the checklist extractor and the matching rule."""
        self._pipeline = pipeline
        self._extractor = extractor
        self._matcher = matcher

    def run(self, rfp_dir: Path, answer_key_path: Path, folder: ResultsFolder) -> dict[str, Any]:
        """Evaluate every RFP named in the answer key, write the result files and return the summary."""
        answer_keys: dict[str, list[str]] = defaultdict(list)
        for row in BenchmarkCsv.read(answer_key_path, ANSWER_KEY_COLUMNS):
            if row["document_name"]:
                answer_keys[row["rfp_file"]].append(row["document_name"])
        missing = [name for name in answer_keys if not (rfp_dir / name).is_file()]
        if missing:
            raise ValidationFailedError(f"RFP file(s) not found in {rfp_dir}: {', '.join(missing)}")
        matches: dict[str, ChecklistMatch] = {}
        tokens = 0
        for rfp_file, answer_key in answer_keys.items():
            extracted, used = self._extract(rfp_dir / rfp_file)
            matches[rfp_file] = self._matcher.match(answer_key, extracted)
            tokens += used
        self._write(folder, matches)
        return self._summary(matches, tokens)

    def _extract(self, path: Path) -> tuple[list[str], int]:
        stage_one = self._pipeline.classify_document(path.read_bytes(), SectionExporter.kind_of(path))
        sections = [
            ChecklistSection(section.position, section.heading, section.text, classification.category)
            for section, classification in zip(stage_one.sections, stage_one.classifications, strict=True)
        ]
        items, tokens = self._extractor.extract(sections)
        return [item.document_name for item in items], tokens

    @staticmethod
    def _write(folder: ResultsFolder, matches: dict[str, ChecklistMatch]) -> None:
        folder.write_csv(
            "per_rfp.csv",
            ("rfp_file", "answer_key_items", "extracted_items", "matched", "recall", "precision"),
            (
                (
                    name,
                    len(m.matched) + len(m.missed),
                    len(m.matched) + len(m.extra),
                    len(m.matched),
                    round(m.recall, 4),
                    round(m.precision, 4),
                )
                for name, m in matches.items()
            ),
        )
        folder.write_csv(
            "items.csv",
            ("rfp_file", "result", "answer_key_name", "extracted_name"),
            [
                *((name, "matched", key, found) for name, m in matches.items() for key, found in m.matched),
                *((name, "missed", key, "") for name, m in matches.items() for key in m.missed),
                *((name, "extra", "", found) for name, m in matches.items() for found in m.extra),
            ],
        )

    @staticmethod
    def _summary(matches: dict[str, ChecklistMatch], tokens: int) -> dict[str, Any]:
        results = list(matches.values())
        count = len(results)
        matched = sum(len(m.matched) for m in results)
        expected = matched + sum(len(m.missed) for m in results)
        extracted = matched + sum(len(m.extra) for m in results)
        return {
            "rfps_tested": count,
            "mean_recall": round(sum(m.recall for m in results) / count, 4) if count else 0.0,
            "mean_precision": round(sum(m.precision for m in results) / count, 4) if count else 0.0,
            "micro_recall": round(matched / expected, 4) if expected else 0.0,
            "micro_precision": round(matched / extracted, 4) if extracted else 0.0,
            "rfps_meeting_recall_target": sum(m.recall >= RECALL_TARGET for m in results),
            "rfps_meeting_precision_target": sum(m.precision >= PRECISION_TARGET for m in results),
            "openai_tokens_used": tokens,
            "targets": {"recall_per_rfp": RECALL_TARGET, "precision_per_rfp": PRECISION_TARGET},
            "meets_target": bool(count)
            and all(m.recall >= RECALL_TARGET and m.precision >= PRECISION_TARGET for m in results),
        }
