"""Audit log filtering and CSV export through the API (Module 15)."""

from app.domain.role import Role


def test_audit_log_filters_by_action_type_fr_15_3(client, accounts, api):
    """FR-15.3: the Org Admin filters the log by action type and user."""
    organisation = accounts.organisation()
    admin = accounts.user(Role.ORG_ADMIN, organisation.org_id)
    headers = api.headers_for(admin.email)
    client.post(
        "/users/invitations", json={"name": "Bo", "email": "bo@example.com", "role": "reviewer"}, headers=headers
    )
    page = client.get("/audit-logs", params={"action_type": "USER_INVITATION"}, headers=headers).json()
    assert page["total"] == 1
    assert page["items"][0]["details_json"]["email"] == "bo@example.com"
    by_user = client.get("/audit-logs", params={"user_id": str(admin.user_id)}, headers=headers).json()
    assert by_user["total"] == 2
    assert {"USER_LOGIN", "USER_INVITATION"} <= set(client.get("/audit-logs/action-types", headers=headers).json())


def test_audit_records_contain_required_fields_fr_15_2(client, accounts, api):
    """FR-15.2: each record has user_id, user_name, action_type, project fields, timestamp and details_json."""
    organisation = accounts.organisation()
    headers = api.headers_for(accounts.user(Role.ORG_ADMIN, organisation.org_id).email)
    record = client.get("/audit-logs", headers=headers).json()["items"][0]
    expected = {"user_id", "user_name", "action_type", "project_id", "project_name", "timestamp", "details_json"}
    assert expected <= set(record)


def test_audit_log_is_scoped_to_the_organisation_fr_12_2(client, accounts, api):
    """FR-12.2: an Org Admin sees only the records of their own organisation."""
    first, second = accounts.organisation("First"), accounts.organisation("Second")
    api.headers_for(accounts.user(Role.REVIEWER, second.org_id).email)
    headers = api.headers_for(accounts.user(Role.ORG_ADMIN, first.org_id).email)
    assert client.get("/audit-logs", headers=headers).json()["total"] == 1


def test_audit_log_exports_filtered_csv_fr_15_5(client, accounts, api):
    """FR-15.5: the filtered log downloads as CSV with a header row."""
    organisation = accounts.organisation()
    headers = api.headers_for(accounts.user(Role.ORG_ADMIN, organisation.org_id).email)
    response = client.get("/audit-logs/export.csv", params={"action_type": "USER_LOGIN"}, headers=headers)
    lines = response.text.strip().splitlines()
    assert response.headers["content-type"].startswith("text/csv")
    assert lines[0] == "timestamp,user_id,user_name,action_type,project_id,project_name,details_json"
    assert len(lines) == 2 and ",USER_LOGIN," in lines[1]
