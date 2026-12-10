"""RFP upload, parsing, sections, closing date and requirement registry through the API (Module 1)."""

from datetime import UTC, datetime

from app.domain.role import Role
from tests.fakes.fake_malware_scanner import EICAR_MARKER
from tests.fakes.fake_section_classifier import FakeSectionClassifier
from tests.support.rfp_files import RfpFiles

DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
SAMPLE_SECTIONS = [
    ("1. Introduction", ["Bid closing date: 28/11/2026 at 17:00 hrs."]),
    (
        "2. Technical Specifications",
        [
            "Supply of 4 core router units with installation and commissioning.",
            "The core router shall provide at least 480 Gbps switching capacity.",
            "The core router shall support BGP and MPLS.",
            "Each router must have dual power supply units installed.",
        ],
    ),
    ("3. Commercial Terms", ["Payment shall be made within 30 days of delivery."]),
    ("4. Presales Qualification", ["Bidders must submit three customer references."]),
]


def _engineer(accounts, organisation=None):
    organisation = organisation or accounts.organisation()
    return accounts.user(Role.PRESALES_ENGINEER, organisation.org_id)


def _upload(client, headers, content=None, file_name="Network_RFP.docx", content_type=DOCX_TYPE):
    return client.post(
        "/projects",
        data={"project_name": "Core Network Upgrade", "telecom_client": "PTCL"},
        files={"file": (file_name, content or RfpFiles.docx(SAMPLE_SECTIONS), content_type)},
        headers=headers,
    )


def _uploaded_project(client, accounts, api):
    engineer = _engineer(accounts)
    headers = api.headers_for(engineer.email)
    response = _upload(client, headers)
    assert response.status_code == 202
    return response.json()["project_id"], headers, engineer


def test_upload_creates_project_and_parses_in_background_fr_1_1_fr_1_7(client, accounts, api):
    """FR-1.1, FR-1.7: an accepted .docx creates the project; parsing ends Extracted with timings."""
    project_id, headers, engineer = _uploaded_project(client, accounts, api)
    document = client.get(f"/projects/{project_id}/rfp", headers=headers).json()
    assert document["parse_status"] == "extracted"
    assert document["classified_at"] and document["extracted_at"]
    assert document["classified_target_seconds"] == 60
    project = client.get(f"/projects/{project_id}", headers=headers).json()
    assert project["member_ids"] == [str(engineer.user_id)]
    vault = client.get(f"/projects/{project_id}/vault/RFP", headers=headers).json()
    assert [entry["name"] for entry in vault] == ["Network_RFP.docx"]
    actions = [event["action_type"] for event in client.get(f"/projects/{project_id}/timeline", headers=headers).json()]
    assert actions == ["PROJECT_CREATION", "RFP_UPLOAD", "RFP_PARSING"]


def test_unsupported_and_infected_files_are_rejected_and_audited_fr_1_1_sec_9(client, accounts, api):
    """FR-1.1, SEC-9: wrong type and malware are refused with a reason; nothing is stored."""
    engineer = _engineer(accounts)
    headers = api.headers_for(engineer.email)
    wrong_type = _upload(client, headers, b"plain text", "rates.xlsx", "application/octet-stream")
    assert wrong_type.status_code == 422
    assert "Allowed types: .docx, .pdf" in wrong_type.json()["detail"]
    infected = _upload(client, headers, RfpFiles.pdf(["x"]) + EICAR_MARKER, "scan.pdf", "application/pdf")
    assert "malware" in infected.json()["detail"]
    assert client.get("/projects", headers=headers).json() == []
    admin = accounts.user(Role.ORG_ADMIN, engineer.org_id)
    log = client.get("/audit-logs", params={"action_type": "UPLOAD_REJECTED"}, headers=api.headers_for(admin.email))
    assert log.json()["total"] == 2


def test_only_engineers_may_upload_sec_1(client, accounts, api):
    """SEC-1: a Reviewer cannot create a project by upload."""
    reviewer = accounts.user(Role.REVIEWER, accounts.organisation().org_id)
    assert _upload(client, api.headers_for(reviewer.email)).status_code == 403


def test_sections_are_classified_with_entities_fr_1_3_fr_1_4_fr_1_6(client, accounts, api):
    """FR-1.3, FR-1.4, FR-1.6: sections carry one of five categories; technical entities; generic notice."""
    project_id, headers, _ = _uploaded_project(client, accounts, api)
    sections = client.get(f"/projects/{project_id}/rfp/sections", headers=headers).json()
    assert [section["category"] for section in sections] == ["presales", "technical", "commercial", "presales"]
    technical = sections[1]
    values = {(entity["entity_type"], entity["value"], entity["quantity"]) for entity in technical["entities"]}
    assert ("EQUIPMENT", "core router", 4) in values
    assert ("PROTOCOL", "BGP", None) in values
    assert ("SPEC_VALUE", "480 Gbps", None) in values
    document = client.get(f"/projects/{project_id}/rfp", headers=headers).json()
    assert document["client_format"] == "generic"
    assert document["is_client_format_recognised"] is False


def test_delivery_scope_and_closing_date_candidates_fr_1_5_fr_1_9(client, accounts, api):
    """FR-1.5, FR-1.9: scope from the technical text and a closing-date candidate with its source."""
    project_id, headers, _ = _uploaded_project(client, accounts, api)
    document = client.get(f"/projects/{project_id}/rfp", headers=headers).json()
    assert document["delivery_scope"] == ["supply", "deploy"]
    candidate = document["closing_date_candidates"][0]
    assert candidate["value"] == "2026-11-28T17:00:00+05:00"
    assert "Bid closing date" in candidate["source"]


def test_closing_date_is_confirmed_or_entered_manually_fr_1_9(client, accounts, api):
    """FR-1.9: the engineer enters the closing date in local tender time (Asia/Karachi); it is audited."""
    project_id, headers, _ = _uploaded_project(client, accounts, api)
    response = client.put(
        f"/projects/{project_id}/closing-date", json={"closing_date": "2026-11-28T17:00"}, headers=headers
    )
    stored = datetime.fromisoformat(response.json()["closing_date"])
    assert stored == datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    actions = [event["action_type"] for event in client.get(f"/projects/{project_id}/timeline", headers=headers).json()]
    assert "CLOSING_DATE_SET" in actions


def test_engineer_relabels_a_section_fr_1_8(client, accounts, api):
    """FR-1.8: a section is re-labelled and the change is audited."""
    project_id, headers, _ = _uploaded_project(client, accounts, api)
    section = client.get(f"/projects/{project_id}/rfp/sections", headers=headers).json()[0]
    response = client.put(
        f"/projects/{project_id}/rfp/sections/{section['section_id']}/category",
        json={"category": "legal"},
        headers=headers,
    )
    assert response.json()["category"] == "legal"
    assert client.get(f"/projects/{project_id}/rfp/sections", headers=headers).json()[0]["category"] == "legal"
    invalid = client.put(
        f"/projects/{project_id}/rfp/sections/{section['section_id']}/category",
        json={"category": "marketing"},
        headers=headers,
    )
    assert invalid.status_code == 422


def test_requirements_get_unique_ids_and_constraints_fr_1_10(client, accounts, api):
    """FR-1.10: modal sentences of technical/presales sections become REQ-001...; kinds come from D7."""
    project_id, headers, _ = _uploaded_project(client, accounts, api)
    registry = client.get(f"/projects/{project_id}/requirements", headers=headers).json()
    assert [(row["req_code"], row["kind"], row["category"]) for row in registry] == [
        ("REQ-001", "numeric", "technical"),
        ("REQ-002", "boolean", "technical"),
        ("REQ-003", "descriptive", "technical"),
        ("REQ-004", "descriptive", "presales"),
    ]
    assert {row["status"] for row in registry} == {"proposed"}


def test_accept_edit_merge_and_reject_requirements_fr_1_10(client, accounts, api):
    """FR-1.10: accept, edit, merge selected and reject; decided requirements cannot change again."""
    project_id, headers, _ = _uploaded_project(client, accounts, api)
    rows = {row["req_code"]: row for row in client.get(f"/projects/{project_id}/requirements", headers=headers).json()}
    base = f"/projects/{project_id}/requirements"
    accepted = client.put(
        f"{base}/{rows['REQ-001']['requirement_id']}/status", json={"status": "accepted"}, headers=headers
    )
    assert accepted.json()[0]["status"] == "accepted"
    again = client.put(
        f"{base}/{rows['REQ-001']['requirement_id']}/status", json={"status": "rejected"}, headers=headers
    )
    assert again.status_code == 409
    edited = client.put(
        f"{base}/{rows['REQ-004']['requirement_id']}/text",
        json={"text": "Bidders must submit five customer references."},
        headers=headers,
    ).json()
    assert edited[3]["text"] == "Bidders must submit five customer references."
    merged = client.post(
        f"{base}/merge",
        json={"requirement_ids": [rows["REQ-003"]["requirement_id"], rows["REQ-002"]["requirement_id"]]},
        headers=headers,
    ).json()
    assert (merged[2]["status"], merged[2]["merged_into"]) == ("merged", "REQ-002")
    rejected = client.put(
        f"{base}/{rows['REQ-004']['requirement_id']}/status", json={"status": "rejected"}, headers=headers
    ).json()
    assert rejected[3]["status"] == "rejected"
    decisions = [
        event["details_json"]["decision"]
        for event in client.get(f"/projects/{project_id}/timeline", headers=headers).json()
        if event["action_type"] == "REQUIREMENT_DECISION"
    ]
    assert decisions == ["accepted", "edited", "merged", "rejected"]


def test_reviewer_can_view_but_not_change_the_registry_sec_1(client, accounts, api):
    """SEC-1: a Reviewer reads the registry; changes return 403."""
    project_id, _, engineer = _uploaded_project(client, accounts, api)
    reviewer = accounts.user(Role.REVIEWER, engineer.org_id)
    headers = api.headers_for(reviewer.email)
    registry = client.get(f"/projects/{project_id}/requirements", headers=headers).json()
    requirement_id = registry[0]["requirement_id"]
    refused = client.put(
        f"/projects/{project_id}/requirements/{requirement_id}/status", json={"status": "accepted"}, headers=headers
    )
    assert refused.status_code == 403


def test_other_organisations_cannot_see_the_rfp_fr_12_2(client, accounts, api):
    """FR-12.2: the RFP, its sections and registry are invisible to another organisation."""
    project_id, _, _ = _uploaded_project(client, accounts, api)
    stranger = _engineer(accounts)
    headers = api.headers_for(stranger.email)
    for path in ("rfp", "rfp/sections", "requirements"):
        assert client.get(f"/projects/{project_id}/{path}", headers=headers).status_code == 404


def test_failed_parse_is_shown_and_can_be_retried_fr_1_7_rel_5(client, container, accounts, api):
    """FR-1.7, REL-5: a model error leaves the document Failed with a reason; retry parses it again."""
    container.rfp_pipeline = container.build_rfp_pipeline(
        FakeSectionClassifier(is_failing=True), container.entity_extractor
    )
    project_id, headers, _ = _uploaded_project(client, accounts, api)
    document = client.get(f"/projects/{project_id}/rfp", headers=headers).json()
    assert document["parse_status"] == "failed"
    assert document["parse_error"] == "Parsing failed because of an internal error. Please retry."
    container.rfp_pipeline = container.build_rfp_pipeline(FakeSectionClassifier(), container.entity_extractor)
    retried = client.post(f"/projects/{project_id}/rfp/parsing", headers=headers)
    assert retried.status_code == 202
    assert client.get(f"/projects/{project_id}/rfp", headers=headers).json()["parse_status"] == "extracted"
    assert client.post(f"/projects/{project_id}/rfp/parsing", headers=headers).status_code == 409


def test_models_are_loaded_at_start_up_fr_1_7(settings, container):
    """FR-1.7, PER-1: the API loads the local models when it starts, not on the first upload."""
    import time

    from fastapi.testclient import TestClient

    from app.main import create_app

    classifier = FakeSectionClassifier()
    container.rfp_pipeline = container.build_rfp_pipeline(classifier, container.entity_extractor)
    with TestClient(create_app(settings, container)):
        deadline = time.monotonic() + 10
        while classifier.load_count == 0 and time.monotonic() < deadline:
            time.sleep(0.05)
    assert classifier.load_count == 1


def test_interrupted_parse_is_marked_failed_at_start_up_rel_6(client, container, accounts, api, session):
    """REL-6: a document left in Parsing by a restart becomes Failed and can be retried."""
    from app.api.dependencies import get_rfp_parsing_service
    from app.domain.rfp_document import RFPDocument

    project_id, headers, _ = _uploaded_project(client, accounts, api)
    document = session.query(RFPDocument).one()
    document.parse_status = "parsing"
    session.commit()
    get_rfp_parsing_service(container).recover_interrupted()
    assert client.get(f"/projects/{project_id}/rfp", headers=headers).json()["parse_status"] == "failed"
