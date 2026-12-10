"""Compliance matrix through the API (Module 3, W-13, W-14, W-15)."""

import time
from pathlib import Path

from sqlalchemy import select

from app.ai.evidence_matcher import EvidenceMatcher
from app.domain.ai_usage import AiUsage
from app.domain.audit_log import AuditLog
from app.domain.requirement import Requirement
from app.domain.requirement_status import RequirementStatus
from app.domain.role import Role
from app.infrastructure.rule_config import RuleConfig
from app.infrastructure.specification_record import SpecificationRecord
from app.services.specification_import_service import SpecificationImportService
from tests.fakes.fake_embedding_client import FakeEmbeddingClient
from tests.fakes.fake_malware_scanner import EICAR_MARKER
from tests.fakes.fake_reranker import FakeReranker
from tests.support.datasheet_files import DatasheetFiles

REQUIREMENTS = (
    "The switch shall provide a switching capacity of at least 480 Gbps.",
    "The switch shall support a PoE budget of minimum 740 W.",
    "The switch shall support IPv6.",
    "The switch shall offer full dual stack IPv6 routing in hardware.",
)
DATASHEET = [
    ["Switching capacity: 598 Gbps", "PoE budget: 715 W"],
    ["IPv6: Yes", "Full dual stack IPv6 routing in hardware for every port."],
]


def _database_model(session, org_id, model_number="C1", parameters=None):
    record = SpecificationRecord(
        "Alpha",
        model_number,
        "Core Switch",
        parameters
        or [
            {"label": "Switching capacity", "value": 640.0, "unit": "Gbps", "is_optional": False},
            {"label": "PoE budget", "value": 600.0, "unit": "W", "is_optional": False},
            {"label": "IPv6", "value": "Yes", "unit": None, "is_optional": False},
        ],
    )
    unit_table = RuleConfig(Path(__file__).resolve().parents[2] / "config").unit_table()
    SpecificationImportService(session, org_id, unit_table).import_records([record])


def _project(accounts, api, projects, session, container, texts=REQUIREMENTS):
    engineer = accounts.user(Role.PRESALES_ENGINEER, accounts.organisation().org_id)
    project = projects.project(engineer, "Core refresh", "Telco", equipment=("Core Switch", "core switch", "Router"))
    for number, text in enumerate(texts, start=1):
        requirement = Requirement(
            project_id=project.project_id,
            req_code=Requirement.code_for(number),
            text=text,
            status=RequirementStatus.ACCEPTED,
        )
        requirement.to_constraint(container.constraint_parser)
        session.add(requirement)
    session.commit()
    _database_model(session, engineer.org_id)
    return f"/projects/{project.project_id}/compliance", api.headers_for(engineer.email), engineer


def _add(client, path, headers, vendor="Alpha", model_number="C1"):
    return client.post(
        f"{path}/models",
        json={"vendor": vendor, "model_number": model_number, "category": "Core Switch"},
        headers=headers,
    )


def _datasheet_model(client, path, headers):
    model = _add(client, path, headers, "Beta", "B2").json()["models"][-1]
    upload = client.post(
        f"{path}/models/{model['model_id']}/datasheet",
        files={"file": ("b2.pdf", DatasheetFiles.pdf(DATASHEET), "application/pdf")},
        headers=headers,
    )
    assert upload.status_code == 200
    return upload.json()["models"][-1]


def _confirmed_run(client, path, headers):
    model = _datasheet_model(client, path, headers)
    client.post(f"{path}/models/{model['model_id']}/confirmation", json={}, headers=headers)
    response = client.post(f"{path}/runs", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_database_model_brings_a_confirmed_specification_fr_3_1_fr_3_2(
    client, accounts, api, projects, session, container
):
    """FR-3.1, FR-3.2: a database model needs no confirmation; categories come from the RFP (FR-1.4)."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    matrix = _add(client, path, headers, "alpha", "c1").json()
    (model,) = matrix["models"]
    assert (model["spec_source"], model["spec_confirmed"], len(model["parameters"])) == ("database", True, 3)
    assert matrix["equipment_categories"] == ["Core Switch", "Router"]
    assert matrix["accepted_requirement_count"] == 4


def test_at_most_three_models_are_compared_fr_3_8(client, accounts, api, projects, session, container):
    """FR-3.8: a fourth model and a duplicate are refused; a model can be removed again."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    for number in ("C1", "C2", "C3"):
        assert _add(client, path, headers, model_number=number).status_code == 201
    assert _add(client, path, headers, model_number="C4").status_code == 409
    first = client.get(path, headers=headers).json()["models"][0]
    removed = client.delete(f"{path}/models/{first['model_id']}", headers=headers).json()
    assert [model["model_number"] for model in removed["models"]] == ["C2", "C3"]
    assert _add(client, path, headers, model_number="C2").status_code == 409


def test_datasheet_parameters_must_be_confirmed_before_the_run_fr_3_2(
    client, accounts, api, projects, session, container
):
    """FR-3.2: extracted parameters start unconfirmed; the run is refused until the engineer confirms them."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    model = _datasheet_model(client, path, headers)
    assert (model["spec_source"], model["spec_confirmed"], model["datasheet_name"]) == ("datasheet", False, "b2.pdf")
    assert {parameter["key"] for parameter in model["parameters"]} >= {"switching_capacity", "poe_budget", "ipv6"}
    assert client.post(f"{path}/runs", headers=headers).status_code == 409
    base = f"{path}/models/{model['model_id']}"
    partly = client.post(f"{base}/confirmation", json={"parameter_keys": ["switching_capacity"]}, headers=headers)
    assert partly.json()["models"][0]["spec_confirmed"] is False
    edited = client.put(f"{base}/parameters/poe_budget", json={"value": "745", "unit": "W"}, headers=headers).json()
    poe = next(p for p in edited["models"][0]["parameters"] if p["key"] == "poe_budget")
    assert (poe["value"], poe["is_confirmed"]) == (745.0, False)
    confirmed = client.post(f"{base}/confirmation", json={}, headers=headers).json()
    assert confirmed["models"][0]["spec_confirmed"] is True
    assert client.post(f"{path}/runs", headers=headers).status_code == 200
    assert session.scalars(select(AuditLog).where(AuditLog.action_type == "SPECIFICATION_CONFIRMED")).all()


def test_datasheet_upload_is_validated_fr_3_2_sec_9(client, accounts, api, projects, session, container):
    """FR-3.2, SEC-9: infected or unreadable datasheets are refused; database models take no datasheet."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    database_model = _add(client, path, headers).json()["models"][0]
    other = _add(client, path, headers, "Beta", "B2").json()["models"][1]
    infected = DatasheetFiles.pdf(DATASHEET) + EICAR_MARKER
    url = f"{path}/models/{other['model_id']}/datasheet"
    assert client.post(url, files={"file": ("b.pdf", infected, "application/pdf")}, headers=headers).status_code == 422
    empty = DatasheetFiles.pdf([["No parameters on this page"]])
    assert client.post(url, files={"file": ("b.pdf", empty, "application/pdf")}, headers=headers).status_code == 422
    database_url = f"{path}/models/{database_model['model_id']}/datasheet"
    sheet = DatasheetFiles.pdf(DATASHEET)
    assert (
        client.post(database_url, files={"file": ("a.pdf", sheet, "application/pdf")}, headers=headers).status_code
        == 409
    )


def test_run_rates_every_accepted_requirement_per_model_fr_3_3_fr_3_4_fr_3_5_fr_3_9_fr_3_10(
    client, accounts, api, projects, session, container
):
    """FR-3.3/3.9: rule and evidence rows; FR-3.4 percentages; FR-3.5 NC label; FR-3.10 reason and evidence."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    _add(client, path, headers)
    matrix = _confirmed_run(client, path, headers)
    alpha, beta = matrix["models"]
    ratings = {
        (requirement["req_code"], cell["model_id"]): cell
        for requirement in matrix["requirements"]
        for cell in requirement["cells"]
    }
    assert ratings[("REQ-001", alpha["model_id"])]["rating"] == "FC"
    poe = ratings[("REQ-002", alpha["model_id"])]
    assert (poe["rating"], poe["is_disqualification_risk"]) == ("NC", True)
    assert ratings[("REQ-002", beta["model_id"])]["rating"] == "PC"
    descriptive = ratings[("REQ-004", beta["model_id"])]
    assert descriptive["evidence"].startswith("Datasheet p.2") and descriptive["match_score"] is not None
    assert all(cell["reason"] for cell in ratings.values())
    assert matrix["requirements"][3]["target"] is None and matrix["requirements"][0]["target"] == "≥ 480 Gbps"
    assert alpha["nc_count"] >= 1 and beta["percentage"] > alpha["percentage"]
    assert matrix["generated_at"] is not None


def test_run_records_tokens_and_audit_ops_3_fr_15_1(client, accounts, api, projects, session, container):
    """OPS-3: embedding tokens are stored per project and feature; the run is audited."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    _confirmed_run(client, path, headers)
    usage = session.scalars(select(AiUsage)).one()
    assert (usage.feature, usage.model, usage.tokens > 0) == ("compliance_matching", "fake-embedding", True)
    record = session.scalars(select(AuditLog).where(AuditLog.action_type == "COMPLIANCE_MATRIX_CREATION")).one()
    assert record.details_json["requirement_count"] == 4


def test_override_needs_a_justification_and_survives_re_runs_fr_3_6(
    client, accounts, api, projects, session, container
):
    """FR-3.6: a justification is mandatory; the override is audited and kept when the check runs again."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    _add(client, path, headers)
    matrix = client.post(f"{path}/runs", headers=headers).json()
    cell = matrix["requirements"][1]["cells"][0]
    url = f"{path}/rows/{cell['row_id']}/rating"
    assert client.put(url, json={"rating": "PC", "justification": ""}, headers=headers).status_code == 422
    assert client.put(url, json={"rating": "PC", "justification": "  "}, headers=headers).status_code == 422
    overridden = client.put(url, json={"rating": "PC", "justification": "Second PSU quoted."}, headers=headers).json()
    assert overridden["requirements"][1]["cells"][0]["is_overridden"] is True
    rerun = client.post(f"{path}/runs", headers=headers).json()
    kept = rerun["requirements"][1]["cells"][0]
    assert (kept["rating"], kept["justification"]) == ("PC", "Second PSU quoted.")
    record = session.scalars(select(AuditLog).where(AuditLog.action_type == "COMPLIANCE_OVERRIDE")).one()
    assert record.details_json["previous_rating"] == "NC"


def test_export_writes_xlsx_to_approved_fr_3_7(client, accounts, api, projects, session, container):
    """FR-3.7: the matrix is exported as .xlsx into /Approved and can be downloaded; export before a run is refused."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    _add(client, path, headers)
    assert client.post(f"{path}/export", headers=headers).status_code == 409
    client.post(f"{path}/runs", headers=headers)
    exported = client.post(f"{path}/export", headers=headers).json()
    assert exported == {"folder": "Approved", "file_name": "Compliance_Matrix_Core_refresh.xlsx"}
    project_path = path.removesuffix("/compliance")
    download = client.get(f"{project_path}/vault/Approved/{exported['file_name']}", headers=headers)
    assert download.status_code == 200 and download.content[:2] == b"PK"
    assert session.scalars(select(AuditLog).where(AuditLog.action_type == "DOCUMENT_EXPORT")).one()


def test_failed_run_keeps_the_last_saved_matrix_rel_5_rel_6(client, accounts, api, projects, session, container):
    """REL-5, REL-6: an OpenAI failure returns 503 with a retry message and the saved matrix is unchanged."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    before = _confirmed_run(client, path, headers)
    container.evidence_matcher = EvidenceMatcher(FakeEmbeddingClient(is_failing=True), FakeReranker(), 5)
    failed = client.post(f"{path}/runs", headers=headers)
    assert failed.status_code == 503 and "retry" in failed.json()["detail"]
    assert client.get(path, headers=headers).json() == before


def test_run_needs_accepted_requirements_fr_3_3(client, accounts, api, projects, session, container):
    """Figure 3.31: only accepted requirements are rated; with none the run is refused."""
    path, headers, _ = _project(accounts, api, projects, session, container, texts=())
    _add(client, path, headers)
    assert client.post(f"{path}/runs", headers=headers).status_code == 409


def test_roles_and_organisations_are_enforced_sec_1_fr_12_2(client, accounts, api, projects, session, container):
    """SEC-1: reviewers may view but not change the matrix; FR-12.2: another organisation gets 404."""
    path, headers, engineer = _project(accounts, api, projects, session, container)
    _add(client, path, headers)
    reviewer = api.headers_for(accounts.user(Role.REVIEWER, engineer.org_id).email)
    assert client.get(path, headers=reviewer).status_code == 200
    assert client.post(f"{path}/runs", headers=reviewer).status_code == 403
    outsider = accounts.user(Role.PRESALES_ENGINEER, accounts.organisation("Other").org_id)
    other_headers = api.headers_for(outsider.email)
    assert client.get(path, headers=other_headers).status_code == 404
    assert _add(client, path, other_headers).status_code == 404


def test_hundred_requirements_and_three_models_within_thirty_seconds_per_2(
    client, accounts, api, projects, session, container
):
    """PER-2: 100 requirement rows per model and three models complete within 30 s (fakes for the AI services)."""
    texts = [f"The switch shall provide a switching capacity of at least {400 + n} Gbps." for n in range(50)]
    texts += [f"The switch shall offer feature number {n} for operations staff." for n in range(50)]
    path, headers, engineer = _project(accounts, api, projects, session, container, texts=tuple(texts))
    for number in ("C2", "C3"):
        _database_model(session, engineer.org_id, number)
    for number in ("C1", "C2", "C3"):
        _add(client, path, headers, model_number=number)
    started = time.perf_counter()
    matrix = client.post(f"{path}/runs", headers=headers).json()
    assert time.perf_counter() - started < 30
    assert len(matrix["requirements"]) == 100 and all(len(row["cells"]) == 3 for row in matrix["requirements"])


def test_uploaded_and_exported_documents_are_saved_to_their_vault_folder_fr_9_2(
    client, accounts, api, projects, session, container
):
    """FR-9.2: an uploaded datasheet lands in /Drafts and an exported matrix in /Approved, with no extra step."""
    path, headers, _ = _project(accounts, api, projects, session, container)
    _confirmed_run(client, path, headers)
    exported = client.post(f"{path}/export", headers=headers).json()
    vault = path.removesuffix("/compliance") + "/vault"
    names = {
        folder: [entry["name"] for entry in client.get(f"{vault}/{folder}", headers=headers).json()]
        for folder in ("Drafts", "Approved")
    }
    assert names == {"Drafts": ["b2.pdf"], "Approved": [exported["file_name"]]}
