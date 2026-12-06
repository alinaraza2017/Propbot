"""Benchmark harness commands end to end with fakes for the models (QUA-1, QUA-2, QUA-3).

All RFPs, answer keys and labels here are synthetic test fixtures, not benchmark data.
"""

import json

from app.ai.checklist_document import ChecklistDocument, ChecklistExtraction
from app.domain.team import Team
from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.checklist_evaluation import ChecklistEvaluation
from evaluation.checklist_matcher import ChecklistMatcher
from evaluation.evaluation_cli import EvaluationCli
from evaluation.results_folder import ResultsFolder
from evaluation.section_exporter import SECTION_COLUMNS
from tests.fakes.fake_llm_client import FakeLLMClient
from tests.support.rfp_files import RfpFiles

RFP = RfpFiles.docx(
    [
        ("1. Technical Specifications", ["The router shall support 10 Gbps uplinks."]),
        ("2. Submission Requirements", ["Bidders must submit a bid security and a company profile."]),
    ]
)


def _document(name: str) -> ChecklistDocument:
    return ChecklistDocument(
        document_name=name,
        mandatory=True,
        responsible_team=Team.SALES,
        source_sentence="Bidders must submit a bid security and a company profile.",
        section_number=2,
    )


def test_checklist_run_scores_each_rfp_against_its_answer_key_qua_2(container, tmp_path):
    """QUA-2: the production pipeline and extractor run per RFP; recall, precision and tokens are reported."""
    container.llm_client = FakeLLMClient(
        ChecklistExtraction(documents=[_document("Bid security"), _document("Brochure")]), tokens=300
    )
    rfp_dir = tmp_path / "rfps"
    rfp_dir.mkdir()
    (rfp_dir / "rfp1.docx").write_bytes(RFP)
    answer_key = tmp_path / "answer_key.csv"
    BenchmarkCsv.write(
        answer_key, ("rfp_file", "document_name"), [("rfp1.docx", "Bid Security"), ("rfp1.docx", "Company profile")]
    )
    folder = ResultsFolder(tmp_path / "results", "qua2")
    evaluation = ChecklistEvaluation(container.rfp_pipeline, container.build_checklist_extractor(), ChecklistMatcher())
    summary = evaluation.run(rfp_dir, answer_key, folder)
    assert (summary["rfps_tested"], summary["mean_recall"], summary["mean_precision"]) == (1, 0.5, 0.5)
    assert summary["openai_tokens_used"] == 300
    assert not summary["meets_target"]
    items = BenchmarkCsv.read(folder.file("items.csv"), ("result",))
    assert sorted(item["result"] for item in items) == ["extra", "matched", "missed"]


def test_export_then_rule_evaluation_through_the_command_line_qua_1_qua_3(settings, tmp_path):
    """QUA-1, QUA-3: export writes an unlabelled section CSV; a run writes run.json with inputs and model names."""
    rfp = tmp_path / "rfp1.docx"
    rfp.write_bytes(RFP)
    sections_csv = tmp_path / "sections.csv"
    cli = EvaluationCli(settings)
    assert cli.run(["export-sections", str(rfp), "--output", str(sections_csv)]) == 0
    sections = BenchmarkCsv.read(sections_csv, SECTION_COLUMNS)
    assert [row["heading"] for row in sections] == ["1. Technical Specifications", "2. Submission Requirements"]
    assert {row["category"] for row in sections} == {""}

    specifications = tmp_path / "specs.csv"
    BenchmarkCsv.write(
        specifications,
        ("vendor", "model_number", "category", "parameter", "value", "unit", "is_optional"),
        [("Vendor", "R1", "router", "uplink speed", "10", "Gbps", "")],
    )
    cases = tmp_path / "cases.csv"
    BenchmarkCsv.write(
        cases,
        ("case_id", "requirement_text", "vendor", "model_number", "expected_rating"),
        [("c1", "The router shall support an uplink speed of at least 10 Gbps.", "Vendor", "R1", "FC")],
    )
    results = tmp_path / "results"
    arguments = ["--results-dir", str(results), "qua3", "--cases", str(cases), "--specifications", str(specifications)]
    assert cli.run(arguments) == 0
    run = json.loads(next(results.glob("*-qua3/run.json")).read_text(encoding="utf-8"))
    assert run["measure"] == "QUA-3"
    assert set(run["inputs"]) == {"cases.csv", "specs.csv"}
    assert run["metadata"]["models"]["section_classifier"]["name"] == settings.classifier_model
    assert run["summary"]["agreement"] == 1.0


def test_invalid_input_ends_with_a_message_and_exit_code_1_qua_3(settings, tmp_path, capsys):
    """QUA-3: a cases file without the expected columns is refused with the missing column named."""
    cases = tmp_path / "cases.csv"
    BenchmarkCsv.write(cases, ("case_id", "requirement_text"), [("c1", "text")])
    specifications = tmp_path / "specs.json"
    specifications.write_text("[]", encoding="utf-8")
    arguments = ["--results-dir", str(tmp_path), "qua3", "--cases", str(cases), "--specifications", str(specifications)]
    assert EvaluationCli(settings).run(arguments) == 1
    assert "vendor" in capsys.readouterr().err
