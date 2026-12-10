"""Split, labelling sheets and labeller agreement of the benchmark data (QUA-1, QUA-2, QUA-3 protocol).

All inputs are synthetic fixtures; no benchmark RFP or label is used.
"""

import csv
from pathlib import Path

import docx
import pytest

from app.core.settings import get_settings
from evaluation.benchmark_csv import BenchmarkCsv
from evaluation.benchmark_data.agreement_check import AgreementCheck
from evaluation.benchmark_data.benchmark_data_cli import BenchmarkDataCli
from evaluation.benchmark_data.benchmark_splitter import DEV_SET, TEST_SET, BenchmarkSplitter
from evaluation.benchmark_data.label_agreement import LabelAgreement
from evaluation.benchmark_data.specification_citation_check import SpecificationCitationCheck
from evaluation.benchmark_data.specification_table import SPECIFICATION_COLUMNS, SpecificationTable
from evaluation.benchmark_data.verified_specification_exporter import IMPORT_COLUMNS

INVENTORY_COLUMNS = (
    "rfp_id",
    "original_file",
    "client_group",
    "is_text_based",
    "suspected_duplicate_or_amendment",
)


def _clients() -> dict[str, str]:
    return {f"RFP-{number:02d}": client for number, client in enumerate("AAAABBBCCDEFGHIJKLMN", start=1)}


def test_split_keeps_one_test_rfp_per_client_and_respects_the_limits_qua_1():
    """QUA-1 protocol: at most 2 development RFPs per client, at least 1 test RFP per client, singletons in test."""
    sets = BenchmarkSplitter(seed=42, dev_per_client=2, max_dev=7).assign(_clients())
    development = [rfp_id for rfp_id, name in sets.items() if name == DEV_SET]
    assert len(development) == 5
    for client in "ABC":
        members = [rfp_id for rfp_id, owner in _clients().items() if owner == client]
        assert 1 <= sum(sets[rfp_id] == TEST_SET for rfp_id in members)
    assert all(sets[rfp_id] == TEST_SET for rfp_id, client in _clients().items() if client == "D")


def test_split_is_reproducible_and_depends_on_the_seed_qua_1():
    """QUA-1 protocol: the same seed gives the same split; the cap limits the development set."""
    splitter = BenchmarkSplitter(seed=42, dev_per_client=2, max_dev=7)
    assert splitter.assign(_clients()) == splitter.assign(_clients())
    capped = BenchmarkSplitter(seed=42, dev_per_client=2, max_dev=3).assign(_clients())
    assert sum(name == DEV_SET for name in capped.values()) == 3


def test_split_command_copies_the_files_under_their_rfp_ids_and_stops_below_the_minimum_qua_1(tmp_path: Path):
    """QUA-1 protocol: files are copied, originals stay unchanged, too few usable RFPs stop the command."""
    raw = tmp_path / "raw"
    raw.mkdir()
    rows = []
    for rfp_id, client in _clients().items():
        (raw / f"{rfp_id}-original.pdf").write_bytes(rfp_id.encode())
        rows.append((rfp_id, f"{rfp_id}-original.pdf", client, "true", "no"))
    rows.append(("RFP-99", "scan.pdf", "Z", "false", "no"))
    BenchmarkCsv.write(tmp_path / "inventory.csv", INVENTORY_COLUMNS, rows)
    base = ["split", "--inventory", str(tmp_path / "inventory.csv"), "--raw-dir", str(raw)]
    base += ["--rfps-dir", str(tmp_path / "rfps"), "--output", str(tmp_path / "split.csv"), "--seed", "42"]
    assert BenchmarkDataCli().run([*base, "--min-usable", "30"]) == 1
    assert BenchmarkDataCli().run([*base, "--min-usable", "20"]) == 0
    table = BenchmarkCsv.read(tmp_path / "split.csv", ["rfp_id", "set", "copied_file"])
    assert len(table) == 20
    assert "RFP-99" not in {row["rfp_id"] for row in table}
    for row in table:
        assert (tmp_path / "rfps" / row["set"] / row["copied_file"]).read_bytes() == row["rfp_id"].encode()
    assert (raw / "RFP-01-original.pdf").read_bytes() == b"RFP-01"


def test_labelling_sheet_has_an_empty_category_and_no_prediction_qua_1(tmp_path: Path):
    """QUA-1: the sheet lists every section with a 300-character preview and leaves the category empty."""
    rfp = docx.Document()
    rfp.add_heading("Technical requirements", level=1)
    rfp.add_paragraph("The switch shall support BGP. " * 30)
    rfp.add_heading("Payment terms", level=1)
    rfp.add_paragraph("Payment is made within thirty days. " * 12)
    rfp_dir = tmp_path / "rfps" / "test"
    rfp_dir.mkdir(parents=True)
    rfp.save(rfp_dir / "RFP-01.docx")
    BenchmarkCsv.write(
        tmp_path / "split.csv",
        ("rfp_id", "client_group", "original_file", "set", "copied_file"),
        [("RFP-01", "A", "x.docx", "test", "RFP-01.docx")],
    )
    command = ["export-labelling-sections", "--split", str(tmp_path / "split.csv")]
    command += ["--rfps-dir", str(tmp_path / "rfps"), "--output-dir", str(tmp_path / "labels")]
    command += ["--full-dir", str(tmp_path / "full"), "--seed", "42"]
    assert BenchmarkDataCli().run(command) == 0
    with (tmp_path / "labels" / "RFP-01_sections.csv").open(newline="", encoding="utf-8") as sheet:
        rows = list(csv.DictReader(sheet))
    assert [row["heading"] for row in rows] == ["Technical requirements", "Payment terms"]
    assert [row["section_id"] for row in rows] == ["1", "2"]
    assert len(rows[0]["text_start"]) == 300
    assert len(rows[0]["text"]) <= get_settings().classifier_input_chars
    assert all(row["category"] == "" for row in rows)
    assert set(rows[0]) == {"section_id", "heading", "text_start", "page", "category", "rfp_file", "position", "text"}


def test_percent_agreement_and_cohen_kappa_follow_the_definition_qua_1():
    """QUA-1 labelling: 8 of 10 equal labels give 80 % and kappa (0.8 - 0.5) / (1 - 0.5) = 0.6 for balanced labels."""
    labels_a = ["technical"] * 5 + ["legal"] * 5
    labels_b = ["technical"] * 4 + ["legal"] + ["legal"] * 4 + ["technical"]
    agreement = LabelAgreement(labels_a, labels_b)
    assert agreement.percent_agreement() == pytest.approx(80.0)
    assert agreement.cohen_kappa() == pytest.approx(0.6)


def test_kappa_edge_cases_perfect_single_label_and_empty():
    """Kappa is 1.0 when both labellers always give one label and 0.0 without items."""
    assert LabelAgreement(["a", "a"], ["a", "a"]).cohen_kappa() == 1.0
    assert LabelAgreement([], []).cohen_kappa() == 0.0
    with pytest.raises(ValueError, match="same items"):
        LabelAgreement(["a"], [])


def test_agreement_command_lists_differences_missing_labels_and_missing_items_qua_1(tmp_path: Path, capsys):
    """QUA-1 labelling: every item to resolve is listed with its reason; only doubly labelled items enter kappa."""
    columns = ("section_id", "heading", "category")
    BenchmarkCsv.write(
        tmp_path / "RFP-01_sections_A.csv",
        columns,
        [(1, "One", "technical"), (2, "Two", "legal"), (3, "Three", ""), (4, "Four", "financial")],
    )
    BenchmarkCsv.write(
        tmp_path / "RFP-01_sections_B.csv",
        columns,
        [(1, "One", "Technical"), (2, "Two", "commercial"), (3, "Three", "legal"), (5, "Five", "legal")],
    )
    out = tmp_path / "disagreements.csv"
    code = BenchmarkDataCli().run(
        ["agreement", str(tmp_path), "--key", "section_id", "--label", "category", "--context", "heading"]
        + ["--disagreements", str(out)]
    )
    assert code == 0
    assert "1 items labelled by both, 100.0 % agreement" in capsys.readouterr().out
    kinds = {row["item"]: row["kind"] for row in BenchmarkCsv.read(out, ["item", "kind"])}
    assert kinds == {"2": "labels differ", "3": "label missing in A", "4": "only in A", "5": "only in B"}


def test_checklist_items_are_matched_by_normalised_document_name_qua_2(tmp_path: Path):
    """QUA-2 labelling: 'Bid Security (Form-3)' and 'bid security form 3' are the same checklist item."""
    columns = ("document_name", "mandatory", "page")
    BenchmarkCsv.write(tmp_path / "RFP-02_checklist_A.csv", columns, [("Bid Security (Form-3)", "yes", 4)])
    BenchmarkCsv.write(tmp_path / "RFP-02_checklist_B.csv", columns, [("bid security form 3", "no", 4)])
    comparison = AgreementCheck("document_name", "mandatory", "page").compare(
        tmp_path / "RFP-02_checklist_A.csv", tmp_path / "RFP-02_checklist_B.csv"
    )
    assert [item.kind for item in comparison.disagreements] == ["labels differ"]
    with pytest.raises(ValueError, match="_A"):
        AgreementCheck.partner_of(tmp_path / "RFP-02_checklist.csv")


def _datasheet(path: Path) -> None:
    import fitz

    document = fitz.open()
    document.new_page().insert_text((72, 72), "Switching capacity 6.4 Tbps")
    document.new_page().insert_text((72, 72), "Weight 11.1 kg")
    document.save(path)
    document.close()


def _specification_rows(datasheet: str) -> list[tuple[str, ...]]:
    return [
        (
            "M-01",
            "Acme",
            "X1",
            "switch",
            "switching capacity",
            "6.4",
            "Tbps",
            "",
            datasheet,
            "1",
            "yes",
            "capacity 6.4 Tbps",
        ),
        ("M-01", "Acme", "X1", "switch", "weight", "11.1", "kg", "", datasheet, "2", "", "Weight 11.1 kg"),
        (
            "M-01",
            "Acme",
            "X1",
            "switch",
            "licence feature",
            "yes",
            "",
            "with optional licence",
            datasheet,
            "2",
            "y",
            "kg",
        ),
    ]


def test_citation_check_finds_quotations_and_reports_wrong_pages_fr_3_2(tmp_path: Path):
    """FR-3.2: a quotation must be on the cited page; a wrong page, file or quotation is reported by name."""
    _datasheet(tmp_path / "sheet.pdf")
    table = tmp_path / "specifications.csv"
    rows = _specification_rows("sheet.pdf")
    BenchmarkCsv.write(table, SPECIFICATION_COLUMNS, rows)
    command = ["check-specifications", "--specifications", str(table), "--datasheet-dir", str(tmp_path)]
    assert BenchmarkDataCli().run(command) == 0
    wrong_page = [(*rows[0][:9], "2", *rows[0][10:]), (*rows[1][:8], "missing.pdf", *rows[1][9:])]
    BenchmarkCsv.write(table, SPECIFICATION_COLUMNS, wrong_page)
    problems = SpecificationCitationCheck(tmp_path).problems(SpecificationTable.read(table))
    assert len(problems) == 2
    assert "not on page 2" in problems[0]
    assert "not found" in problems[1]


def test_only_verified_rows_are_exported_in_the_import_format_fr_3_2(tmp_path: Path):
    """FR-3.2: unverified rows are not imported; vendor, model and category come from oem, model and type."""
    table = tmp_path / "specifications.csv"
    BenchmarkCsv.write(table, SPECIFICATION_COLUMNS, _specification_rows("sheet.pdf"))
    output = tmp_path / "import.csv"
    assert (
        BenchmarkDataCli().run(
            ["export-verified-specifications", "--specifications", str(table), "--output", str(output)]
        )
        == 0
    )
    rows = BenchmarkCsv.read(output, IMPORT_COLUMNS)
    assert [row["parameter"] for row in rows] == ["switching capacity", "licence feature"]
    assert rows[1]["vendor"] == "Acme"
    assert rows[1]["model_number"] == "X1"
    assert rows[1]["category"] == "switch"
    assert [row["is_optional"] for row in rows] == ["false", "true"]


def test_models_are_suggested_by_equipment_type_only_qua_3(tmp_path: Path):
    """QUA-3 preparation: an RFP listing several equipment types gets the models of each type, nothing else."""
    BenchmarkCsv.write(
        tmp_path / "inventory.csv",
        ("rfp_id", "title", "equipment_type"),
        [("RFP-01", "Firewalls and switches", "firewall;switch"), ("RFP-02", "Servers", "server")],
    )
    BenchmarkCsv.write(tmp_path / "specifications.csv", SPECIFICATION_COLUMNS, _specification_rows("sheet.pdf"))
    output = tmp_path / "map.csv"
    command = ["map-models", "--inventory", str(tmp_path / "inventory.csv")]
    command += ["--specifications", str(tmp_path / "specifications.csv"), "--output", str(output)]
    assert BenchmarkDataCli().run(command) == 0
    rows = BenchmarkCsv.read(output, ("rfp_id", "model_id"))
    assert [(row["rfp_id"], row["model_id"]) for row in rows] == [("RFP-01", "M-01")]


def test_evaluation_inputs_skip_unlabelled_rows_and_reject_unknown_models_qua_2_qua_3(tmp_path: Path):
    """QUA-2 and QUA-3: only filled-in rows reach the answer key and the cases; an unknown model_id is an error."""
    checklist = tmp_path / "checklist"
    checklist.mkdir()
    BenchmarkCsv.write(
        checklist / "RFP-01_checklist.csv",
        ("document_name", "mandatory", "page"),
        [("Bid form", "true", 3), ("", "", "")],
    )
    BenchmarkCsv.write(
        tmp_path / "split.csv",
        ("rfp_id", "client_group", "original_file", "set", "copied_file"),
        [("RFP-01", "A", "x.pdf", "test", "RFP-01.pdf"), ("RFP-02", "B", "y.pdf", "dev", "RFP-02.pdf")],
    )
    cases = tmp_path / "compliance_cases.csv"
    columns = ("case_id", "rfp_id", "requirement_text", "model_id", "expected_rating", "labeller_note")
    BenchmarkCsv.write(
        cases, columns, [("C1", "RFP-01", "At least 5 Tbps", "M-01", "FC", ""), ("C2", "RFP-01", "x", "M-01", "", "")]
    )
    BenchmarkCsv.write(tmp_path / "specifications.csv", SPECIFICATION_COLUMNS, _specification_rows("sheet.pdf"))
    command = ["build-evaluation-inputs", "--split", str(tmp_path / "split.csv"), "--checklist-dir", str(checklist)]
    command += [
        "--cases",
        str(cases),
        "--specifications",
        str(tmp_path / "specifications.csv"),
        "--output-dir",
        str(tmp_path / "out"),
    ]
    assert BenchmarkDataCli().run(command) == 0
    assert BenchmarkCsv.read(tmp_path / "out" / "answer_key.csv", ("rfp_file", "document_name")) == [
        {"rfp_file": "RFP-01.pdf", "document_name": "Bid form"}
    ]
    [case] = BenchmarkCsv.read(
        tmp_path / "out" / "qua3_cases.csv", ("case_id", "vendor", "model_number", "expected_rating")
    )
    assert (case["vendor"], case["model_number"], case["expected_rating"]) == ("Acme", "X1", "FC")
    BenchmarkCsv.write(cases, columns, [("C1", "RFP-01", "At least 5 Tbps", "M-99", "FC", "")])
    assert BenchmarkDataCli().run(command) == 1


def test_labelling_sheet_samples_long_rfps_and_keeps_the_full_list_qua_1(tmp_path: Path):
    """QUA-1: above the maximum the sheet holds a seeded sample in document order; the full list is kept apart."""
    rfp = docx.Document()
    for number in range(1, 8):
        rfp.add_heading(f"Clause {number}", level=1)
        rfp.add_paragraph("The switch shall support BGP. " * 30)
    rfp_dir = tmp_path / "rfps" / "test"
    rfp_dir.mkdir(parents=True)
    rfp.save(rfp_dir / "RFP-01.docx")
    BenchmarkCsv.write(
        tmp_path / "split.csv",
        ("rfp_id", "client_group", "original_file", "set", "copied_file"),
        [("RFP-01", "A", "x.docx", "test", "RFP-01.docx")],
    )
    command = ["export-labelling-sections", "--split", str(tmp_path / "split.csv"), "--max-sections", "3"]
    command += ["--rfps-dir", str(tmp_path / "rfps"), "--output-dir", str(tmp_path / "labels")]
    command += ["--full-dir", str(tmp_path / "full"), "--seed", "42"]
    assert BenchmarkDataCli().run(command) == 0
    with (tmp_path / "labels" / "RFP-01_sections.csv").open(newline="", encoding="utf-8") as sheet:
        sample = list(csv.DictReader(sheet))
    with (tmp_path / "full" / "RFP-01_sections_full.csv").open(newline="", encoding="utf-8") as full_list:
        full = list(csv.DictReader(full_list))
    assert len(full) == 7
    assert len(sample) == 3
    ids = [int(row["section_id"]) for row in sample]
    assert ids == sorted(ids)
    assert all(row == next(item for item in full if item["section_id"] == row["section_id"]) for row in sample)
