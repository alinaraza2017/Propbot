"""Vault search, project status, vault folders and timeline through the API (Module 9, FR-15.6)."""

import time

from app.domain.role import Role
from app.domain.vault_folder import VaultFolder
from app.infrastructure.file_vault import FileVault


def _engineer(accounts):
    organisation = accounts.organisation()
    return accounts.user(Role.PRESALES_ENGINEER, organisation.org_id)


def test_full_text_search_ranks_matching_projects_fr_9_3(client, accounts, api, projects):
    """FR-9.3: tsvector search finds projects by RFP text, equipment and client."""
    engineer = _engineer(accounts)
    projects.project(engineer, "Core Upgrade", "PTCL", "dual power supply core router", ("Core Router",))
    projects.project(engineer, "Metro Ethernet", "Zong", "metro ethernet switches", ("Access Switch",))
    headers = api.headers_for(engineer.email)
    found = client.get("/projects", params={"q": "power supply router"}, headers=headers).json()
    assert [row["name"] for row in found] == ["Core Upgrade"]
    assert found[0]["equipment_types"] == ["Core Router"]
    assert [row["name"] for row in client.get("/projects", params={"q": "Zong"}, headers=headers).json()] == [
        "Metro Ethernet"
    ]


def test_search_filters_by_client_equipment_status_and_date_fr_9_3(client, accounts, api, projects):
    """FR-9.3: filters by telecom company, equipment type, status and date range."""
    engineer = _engineer(accounts)
    projects.project(engineer, "Core Upgrade", "PTCL", "", ("Core Router",))
    projects.project(engineer, "Metro Ethernet", "Zong", "", ("Access Switch",))
    headers = api.headers_for(engineer.email)

    def names(**params):
        return [row["name"] for row in client.get("/projects", params=params, headers=headers).json()]

    assert names(telecom_client="PTCL") == ["Core Upgrade"]
    assert names(equipment_type="access switch") == ["Metro Ethernet"]
    assert names(status="won") == []
    assert names(date_to="2000-01-01T00:00:00Z") == []
    options = client.get("/projects/filter-options", headers=headers).json()
    assert options == {"telecom_clients": ["PTCL", "Zong"], "equipment_types": ["Access Switch", "Core Router"]}


def test_search_is_limited_to_the_organisation_fr_12_2(client, accounts, api, projects):
    """FR-12.2: projects of another organisation never appear and cannot be opened."""
    engineer = _engineer(accounts)
    stranger = _engineer(accounts)
    other = projects.project(stranger, "Secret Bid", "PTCL", "core router")
    headers = api.headers_for(engineer.email)
    assert client.get("/projects", params={"q": "core router"}, headers=headers).json() == []
    assert client.get(f"/projects/{other.project_id}", headers=headers).status_code == 404
    assert client.get(f"/projects/{other.project_id}/vault", headers=headers).status_code == 404


def test_status_follows_lifecycle_and_is_audited_fr_9_6(client, accounts, api, projects):
    """FR-9.6: active -> submitted -> won; invalid moves are refused; changes appear in the timeline."""
    engineer = _engineer(accounts)
    project = projects.project(engineer, "Core Upgrade", "PTCL")
    headers = api.headers_for(engineer.email)
    url = f"/projects/{project.project_id}/status"
    assert client.put(url, json={"status": "won"}, headers=headers).status_code == 409
    assert client.put(url, json={"status": "submitted"}, headers=headers).json()["status"] == "submitted"
    assert client.put(url, json={"status": "won"}, headers=headers).json()["status"] == "won"
    timeline = client.get(f"/projects/{project.project_id}/timeline", headers=headers).json()
    assert [record["details_json"] for record in timeline] == [
        {"from": "active", "to": "submitted"},
        {"from": "submitted", "to": "won"},
    ]


def test_reviewer_and_read_only_cannot_change_status_sec_1(client, accounts, api, projects):
    """SEC-1, FR-9.6: only the engineer or Org Admin changes the status."""
    engineer = _engineer(accounts)
    project = projects.project(engineer, "Core Upgrade", "PTCL")
    for role in (Role.REVIEWER, Role.READ_ONLY):
        headers = api.headers_for(accounts.user(role, engineer.org_id).email)
        response = client.put(f"/projects/{project.project_id}/status", json={"status": "submitted"}, headers=headers)
        assert response.status_code == 403
        assert client.get("/projects", headers=headers).status_code == 200


def test_read_only_user_cannot_open_timeline_fr_15_6(client, accounts, api, projects):
    """FR-15.6: the timeline is for the Org Admin and the engineer (W-42)."""
    engineer = _engineer(accounts)
    project = projects.project(engineer, "Core Upgrade", "PTCL")
    reader = api.headers_for(accounts.user(Role.READ_ONLY, engineer.org_id).email)
    admin = api.headers_for(accounts.user(Role.ORG_ADMIN, engineer.org_id).email)
    assert client.get(f"/projects/{project.project_id}/timeline", headers=reader).status_code == 403
    assert client.get(f"/projects/{project.project_id}/timeline", headers=admin).status_code == 200


def test_vault_lists_four_folders_and_serves_files_fr_9_1(client, accounts, api, projects, settings):
    """FR-9.1, FR-9.5: /RFP, /Drafts, /Approved, /Submission under /vault/<org_id>/<project_id>/."""
    engineer = _engineer(accounts)
    project = projects.project(engineer, "Core Upgrade", "PTCL")
    vault = FileVault(settings.vault_root)
    vault.create_folders(engineer.org_id, project.project_id)
    vault.save(engineer.org_id, project.project_id, VaultFolder.RFP, "tender.pdf", b"%PDF-1.7")
    headers = api.headers_for(engineer.email)
    overview = client.get(f"/projects/{project.project_id}/vault", headers=headers).json()
    assert overview["server_path"] == f"/vault/{engineer.org_id}/{project.project_id}/"
    assert [(row["folder"], row["file_count"]) for row in overview["folders"]] == [
        ("RFP", 1),
        ("Drafts", 0),
        ("Approved", 0),
        ("Submission", 0),
    ]
    files = client.get(f"/projects/{project.project_id}/vault/RFP", headers=headers).json()
    assert [row["name"] for row in files] == ["tender.pdf"]
    assert client.get(f"/projects/{project.project_id}/vault/RFP/tender.pdf", headers=headers).content == b"%PDF-1.7"
    assert client.get(f"/projects/{project.project_id}/vault/RFP/..%2F..%2Fx", headers=headers).status_code == 404


def test_search_of_500_projects_returns_within_3_seconds_per_5(client, accounts, api, projects, session):
    """PER-5: full-text search over 500 projects answers within 3 seconds."""
    engineer = _engineer(accounts)
    for index in range(500):
        projects.project(engineer, f"Bid {index}", "PTCL" if index % 2 else "Zong", f"core router lot {index} fibre")
    headers = api.headers_for(engineer.email)
    started = time.perf_counter()
    response = client.get("/projects", params={"q": "core router fibre", "telecom_client": "PTCL"}, headers=headers)
    assert response.status_code == 200 and len(response.json()) == 250
    assert time.perf_counter() - started < 3.0
