"""Datasheet extraction, evidence matching, export and specification import (FR-3.2, FR-3.7, FR-3.9; D9, D10)."""

import io
import json
import uuid
from pathlib import Path

import openpyxl
import pytest

from app.ai.datasheet_page import DatasheetPage
from app.ai.datasheet_parameter_extractor import DatasheetParameterExtractor
from app.ai.datasheet_reader import DatasheetReader
from app.ai.evidence_matcher import EvidenceMatcher
from app.ai.evidence_passage import EvidencePassage
from app.ai.passage_splitter import PassageSplitter
from app.core.errors import ValidationFailedError
from app.domain.compliance_report import ComplianceReport
from app.domain.compliance_row import ComplianceRow
from app.domain.proposed_model import ProposedModel
from app.domain.rating import Rating
from app.domain.requirement import Requirement
from app.infrastructure.document_exporter import DocumentExporter
from app.infrastructure.rule_config import RuleConfig
from app.infrastructure.specification_file_reader import SpecificationFileReader
from tests.fakes.fake_embedding_client import FakeEmbeddingClient
from tests.fakes.fake_reranker import FakeReranker
from tests.support.datasheet_files import DatasheetFiles

UNITS = RuleConfig(Path(__file__).resolve().parents[2] / "config").unit_table()
SAMPLE_DATASHEET = [
    ["Switching capacity: 598 Gbps", "PoE budget: 740 W"],
    ["Power supply: Dual 600 W", "IPv6 dual stack: Native IPv4/IPv6", "Stacking: optional licence"],
]


def _extractor() -> DatasheetParameterExtractor:
    return DatasheetParameterExtractor(DatasheetReader(), UNITS)


def test_datasheet_parameters_are_extracted_with_page_and_confidence_fr_3_2() -> None:
    """FR-3.2 / D10: "parameter: value unit" lines become parameters; only number+unit values are confident."""
    parameters = _extractor().extract(DatasheetFiles.pdf(SAMPLE_DATASHEET))
    capacity, power = parameters["switching_capacity"], parameters["power_supply"]
    assert (capacity.value, capacity.unit, capacity.page, capacity.is_confident) == (598.0, "Gbps", 1, True)
    assert (power.value, power.unit, power.page, power.is_confident) == ("Dual 600 W", None, 2, False)
    assert parameters["stacking"].is_optional
    entry = capacity.to_entry()
    assert (entry["confidence"], entry["is_confirmed"]) == ("confident", False)


def test_table_rows_come_first_and_duplicates_are_dropped_fr_3_2() -> None:
    """FR-3.2: a table row wins over a later "label: value" line with the same label."""
    pages = [DatasheetPage(1, "PoE budget: 700 W", (("PoE budget", "740 W"), ("Ports", "48")))]
    parameters = _extractor().extract_pages(pages)
    assert parameters["poe_budget"].value == 740.0
    assert parameters["ports"].value == "48"


def test_passages_reference_their_datasheet_page_fr_3_9() -> None:
    """FR-3.9 / D9: datasheet text is split into passages that keep the page number for the evidence."""
    passages = PassageSplitter(200, 20).split([DatasheetPage(3, "Full dual-stack IPv4/IPv6 support.", ())])
    assert passages == [EvidencePassage("Full dual-stack IPv4/IPv6 support.", "Datasheet p.3")]
    assert passages[0].as_evidence() == 'Datasheet p.3 · "Full dual-stack IPv4/IPv6 support."'


def test_evidence_matcher_returns_the_best_reranked_passage_per_model_fr_3_9() -> None:
    """FR-3.9: one embedding call, top-k by cosine similarity, reranking; a model without passages gets none."""
    embedding = FakeEmbeddingClient()
    reranker = FakeReranker()
    first, second, empty = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    result = EvidenceMatcher(embedding, reranker, top_k=2).match(
        ["The switch shall support dual stack IPv6 routing."],
        {
            first: [
                EvidencePassage("Fanless design for quiet offices.", "Datasheet p.1"),
                EvidencePassage("Supports dual stack IPv6 routing in hardware.", "Datasheet p.2"),
            ],
            second: [EvidencePassage("Redundant fans.", "Specification")],
            empty: [],
        },
    )
    assert len(embedding.calls) == 1
    assert result.best_for(0, first).passage.reference == "Datasheet p.2"
    assert result.best_for(0, first).score > result.best_for(0, second).score
    assert result.best_for(0, empty) is None
    assert result.tokens == 4


def test_excel_export_has_labels_colours_and_percentages_fr_3_7_fr_3_5() -> None:
    """FR-3.7: formatted .xlsx; NC cells are red with the disqualification-risk label (FR-3.5, USE-5)."""
    model = ProposedModel(model_id=uuid.uuid4(), vendor="Vendor", model_number="X1", category="Switch")
    requirement = Requirement(requirement_id=uuid.uuid4(), req_code="REQ-001", text="Dual PSU.", kind="boolean")
    row = ComplianceRow(
        requirement_id=requirement.requirement_id,
        model_id=model.model_id,
        rating=Rating.NC.value,
        reason="Not supported.",
        evidence=None,
        needs_review=False,
    )
    report = ComplianceReport("Test bid", None, [model], [requirement], [row], [], 1)
    workbook = openpyxl.load_workbook(io.BytesIO(DocumentExporter().compliance_matrix(report)))
    sheet = workbook.active
    values = [cell.value for cell in sheet[7]]
    assert values[:4] == ["REQ-001", "Dual PSU.", "boolean", "NC – Non-Compliant · Disqualification risk"]
    assert sheet.cell(row=7, column=4).fill.fgColor.rgb.endswith("FFC7CE")
    assert sheet["B3"].value == "0.0% compliant · 1 NC"


def test_specification_files_are_read_from_json_and_csv_d10(tmp_path: Path) -> None:
    """FR-3.2 / D10: the internal database is loaded from team-prepared JSON or CSV files."""
    json_file = tmp_path / "specs.json"
    json_file.write_text(
        json.dumps(
            [
                {
                    "vendor": "V",
                    "model_number": "M1",
                    "category": "Switch",
                    "parameters": [{"label": "PoE budget", "value": "740", "unit": "W"}],
                }
            ]
        )
    )
    csv_file = tmp_path / "specs.csv"
    csv_file.write_text(
        "vendor,model_number,category,parameter,value,unit,is_optional\n"
        "V,M2,Router,Throughput,10,Gbps,no\nV,M2,Router,MPLS,Yes,,yes\n"
    )
    reader = SpecificationFileReader()
    (from_json,) = reader.read(json_file)
    (from_csv,) = reader.read(csv_file)
    assert from_json.parameters[0]["value"] == 740.0
    assert [parameter["label"] for parameter in from_csv.parameters] == ["Throughput", "MPLS"]
    assert from_csv.parameters[1]["is_optional"] is True
    with pytest.raises(ValidationFailedError):
        reader.read(tmp_path / "specs.txt")
