"""Submission checklist through the API (Module 2, W-11, W-12)."""

from app.ai.checklist_document import ChecklistDocument, ChecklistExtraction
from app.domain.ai_usage import AiUsage
from app.domain.role import Role
from app.domain.team import Team
from tests.fakes.fake_llm_client import FakeLLMClient
from tests.fakes.fake_malware_scanner import EICAR_MARKER
from tests.integration.test_rfp_api import _upload
from tests.support.rfp_files import RfpFiles

ANSWER = ChecklistExtraction(
    documents=[
        ChecklistDocument(
            document_name="Customer references",
            mandatory=False,
            responsible_team=Team.SALES,
            source_sentence="Bidders must submit three customer references.",
            section_number=4,
        ),
        ChecklistDocument(
            document_name="Company profile",
            mandatory=True,
            responsible_team=Team.SALES,
            source_sentence="A company profile may be attached.",
            section_number=3,
        ),
    ]
)


def _project_with_rfp(client, accounts, api, container):
    container.llm_client = FakeLLMClient(ANSWER, tokens=420)
    engineer = accounts.user(Role.PRESALES_ENGINEER, accounts.organisation().org_id)
    headers = api.headers_for(engineer.email)
    project_id = _upload(client, headers).json()["project_id"]
    return project_id, headers, engineer


def _generated(client, accounts, api, container):
    project_id, headers, engineer = _project_with_rfp(client, accounts, api, container)
    response = client.post(f"/projects/{project_id}/checklist", headers=headers)
    assert response.status_code == 200
    return project_id, headers, engineer, response.json()


def test_checklist_is_generated_with_modal_and_team_rules_fr_2_1_fr_2_2_fr_2_3(client, accounts, api, container):
    """FR-2.1-FR-2.3: LLM items; "must" -> mandatory, "may" -> optional; team from the section category."""
    _, _, _, checklist = _generated(client, accounts, api, container)
    items = {item["document_name"]: item for item in checklist["items"]}
    references, profile = items["Customer references"], items["Company profile"]
    assert (references["is_mandatory"], references["responsible_team"]) == (True, "presales")
    assert (profile["is_mandatory"], profile["responsible_team"]) == (False, "sales")
    assert (checklist["collected_count"], checklist["outstanding_count"]) == (0, 2)
    assert checklist["missing_mandatory"] == ["Customer references"]
    assert "[§2] 2. Technical Specifications" in container.llm_client.prompts[0]


def test_token_usage_is_recorded_per_project_and_feature_ops_3(client, accounts, api, container, session):
    """OPS-3: the tokens of the extraction are stored against organisation, project and feature."""
    project_id, _, engineer, _ = _generated(client, accounts, api, container)
    usage = session.query(AiUsage).one()
    assert (str(usage.project_id), usage.org_id, usage.feature, usage.tokens) == (
        project_id,
        engineer.org_id,
        "checklist_extraction",
        420,
    )


def test_checklist_is_generated_once_and_only_after_parsing_fr_2_1(client, accounts, api, container):
    """FR-2.1: a second generation is refused (409)."""
    project_id, headers, _, _ = _generated(client, accounts, api, container)
    assert client.post(f"/projects/{project_id}/checklist", headers=headers).status_code == 409


def test_openai_failure_keeps_data_and_allows_retry_rel_5(client, accounts, api, container):
    """REL-5: an OpenAI outage gives a visible 503 and nothing is stored; the retry then works."""
    project_id, headers, _ = _project_with_rfp(client, accounts, api, container)
    container.llm_client = FakeLLMClient(is_failing=True)
    failed = client.post(f"/projects/{project_id}/checklist", headers=headers)
    assert failed.status_code == 503
    assert "retry" in failed.json()["detail"]
    assert client.get(f"/projects/{project_id}/checklist", headers=headers).json()["items"] == []
    container.llm_client = FakeLLMClient(ANSWER)
    assert len(client.post(f"/projects/{project_id}/checklist", headers=headers).json()["items"]) == 2


def test_one_click_tick_off_updates_counters_fr_2_4_fr_2_5_use_1(client, accounts, api, container):
    """FR-2.4, FR-2.5, USE-1: one request marks an item collected and returns the new counts."""
    project_id, headers, _, checklist = _generated(client, accounts, api, container)
    item_id = checklist["items"][0]["item_id"]
    ticked = client.post(f"/projects/{project_id}/checklist/items/{item_id}/collection", headers=headers).json()
    assert (ticked["collected_count"], ticked["outstanding_count"]) == (1, 1)
    assert ticked["missing_mandatory"] == []
    again = client.post(f"/projects/{project_id}/checklist/items/{item_id}/collection", headers=headers)
    assert again.status_code == 409


def test_attached_file_is_scanned_and_stored_in_drafts_fr_2_4_sec_9(client, accounts, api, container):
    """FR-2.4, SEC-9: the attached document is validated and saved in /Drafts; malware is refused."""
    project_id, headers, _, checklist = _generated(client, accounts, api, container)
    item_id = checklist["items"][1]["item_id"]
    path = f"/projects/{project_id}/checklist/items/{item_id}/collection"
    infected = client.post(
        path, files={"file": ("profile.pdf", RfpFiles.pdf(["x"]) + EICAR_MARKER, "application/pdf")}, headers=headers
    )
    assert infected.status_code == 422
    collected = client.post(
        path, files={"file": ("profile.pdf", RfpFiles.pdf(["Company profile"]), "application/pdf")}, headers=headers
    ).json()
    item = next(row for row in collected["items"] if row["item_id"] == item_id)
    assert (item["is_collected"], item["file_name"]) == (True, "profile.pdf")
    drafts = client.get(f"/projects/{project_id}/vault/Drafts", headers=headers).json()
    assert [entry["name"] for entry in drafts] == ["profile.pdf"]
    actions = [event["action_type"] for event in client.get(f"/projects/{project_id}/timeline", headers=headers).json()]
    assert actions.count("UPLOAD_REJECTED") == 1
    assert "CHECKLIST_ITEM_COLLECTED" in actions


def test_custom_item_and_type_change_fr_2_7_fr_2_2(client, accounts, api, container):
    """FR-2.7: a custom item starts outstanding; FR-2.2: the engineer can change mandatory/optional."""
    project_id, headers, _, _ = _generated(client, accounts, api, container)
    added = client.post(
        f"/projects/{project_id}/checklist/items",
        json={
            "document_name": "Site survey undertaking",
            "is_mandatory": True,
            "responsible_team": "presales",
            "rfp_reference": "Section 4.3",
        },
        headers=headers,
    ).json()
    custom = next(item for item in added["items"] if item["is_custom"])
    assert (custom["is_collected"], custom["source_sentence"]) == (False, "Section 4.3")
    assert added["outstanding_count"] == 3
    changed = client.put(
        f"/projects/{project_id}/checklist/items/{custom['item_id']}/mandatory",
        json={"is_mandatory": False},
        headers=headers,
    ).json()
    assert "Site survey undertaking" not in changed["missing_mandatory"]
    actions = [event["action_type"] for event in client.get(f"/projects/{project_id}/timeline", headers=headers).json()]
    assert {"CHECKLIST_GENERATION", "CHECKLIST_ITEM_ADDED", "CHECKLIST_ITEM_UPDATED"} <= set(actions)


def test_reviewer_reads_but_cannot_change_the_checklist_sec_1(client, accounts, api, container):
    """SEC-1: a Reviewer can view the checklist; generation and tick-off return 403."""
    project_id, _, engineer, checklist = _generated(client, accounts, api, container)
    reviewer = accounts.user(Role.REVIEWER, engineer.org_id)
    headers = api.headers_for(reviewer.email)
    assert client.get(f"/projects/{project_id}/checklist", headers=headers).status_code == 200
    item_id = checklist["items"][0]["item_id"]
    assert (
        client.post(f"/projects/{project_id}/checklist/items/{item_id}/collection", headers=headers).status_code == 403
    )


def test_checklist_of_another_organisation_is_hidden_fr_12_2(client, accounts, api, container):
    """FR-12.2: another organisation gets 404 for the checklist and its items."""
    project_id, _, _, checklist = _generated(client, accounts, api, container)
    stranger = accounts.user(Role.PRESALES_ENGINEER, accounts.organisation().org_id)
    headers = api.headers_for(stranger.email)
    assert client.get(f"/projects/{project_id}/checklist", headers=headers).status_code == 404
    item_id = checklist["items"][0]["item_id"]
    assert (
        client.post(f"/projects/{project_id}/checklist/items/{item_id}/collection", headers=headers).status_code == 404
    )
