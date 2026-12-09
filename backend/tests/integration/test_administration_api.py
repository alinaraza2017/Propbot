"""Workspaces, user management, RBAC and tenant isolation through the API (Modules 12, 13)."""

from app.domain.audit_action import AuditAction
from app.domain.audit_log import AuditLog
from app.domain.role import Role

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def _workspace_form(name="Acme Telecom", email="admin@acme.com"):
    return {"name": name, "admin_name": "Acme Admin", "admin_email": email}


def test_super_admin_creates_workspace_with_isolated_storage_fr_12_1_fr_12_2(
    client, accounts, api, container, settings, outbox, session
):
    """FR-12.1, FR-12.2: the workspace gets a row, a vault root, its own collection and an invited Org Admin."""
    super_admin = accounts.user(Role.SUPER_ADMIN, None)
    headers = api.headers_for(super_admin.email)
    response = client.post(
        "/organisations", data=_workspace_form(), files={"logo": ("logo.png", PNG_BYTES, "image/png")}, headers=headers
    )
    assert response.status_code == 201, response.text
    org_id = response.json()["org_id"]
    assert (settings.vault_root / org_id).is_dir()
    assert container.vector_store.collections == [f"kb_{org_id.replace('-', '')}"]
    assert outbox.last_to("admin@acme.com").subject == "Your PropBot invitation"
    assert client.get(f"/organisations/{org_id}/logo", headers=headers).content == PNG_BYTES
    audit = session.query(AuditLog).filter(AuditLog.action_type == AuditAction.WORKSPACE_CREATION.value).one()
    assert str(audit.org_id) == org_id


def test_logo_with_wrong_signature_is_rejected_sec_9(client, accounts, api):
    """SEC-9: a logo whose content is not PNG/JPG is refused and no workspace is created."""
    headers = api.headers_for(accounts.user(Role.SUPER_ADMIN, None).email)
    files = {"logo": ("logo.png", b"not an image at all", "image/png")}
    response = client.post("/organisations", data=_workspace_form(), files=files, headers=headers)
    assert response.status_code == 422
    assert client.get("/organisations", headers=headers).json() == []


def test_organisation_list_counts_active_users_fr_12_3(client, accounts, api):
    """FR-12.3: the list shows each organisation with its number of active users."""
    organisation = accounts.organisation("Counted Org")
    admin = accounts.user(Role.ORG_ADMIN, organisation.org_id)
    accounts.user(Role.REVIEWER, organisation.org_id)
    headers = api.headers_for(accounts.user(Role.SUPER_ADMIN, None).email)
    rows = client.get("/organisations", headers=headers).json()
    assert [(row["name"], row["active_user_count"], row["initial_admin_email"]) for row in rows] == [
        ("Counted Org", 2, admin.email)
    ]


def test_roles_without_permission_get_403_and_no_data_sec_1(client, accounts, api):
    """SEC-1, FR-13.1: a refused request returns 403 and no data."""
    organisation = accounts.organisation()
    engineer_headers = api.headers_for(accounts.user(Role.PRESALES_ENGINEER, organisation.org_id).email)
    admin_headers = api.headers_for(accounts.user(Role.ORG_ADMIN, organisation.org_id).email)
    super_headers = api.headers_for(accounts.user(Role.SUPER_ADMIN, None).email)
    refused = [
        client.get("/users", headers=engineer_headers),
        client.get("/audit-logs", headers=engineer_headers),
        client.get("/organisations", headers=admin_headers),
        client.get("/users", headers=super_headers),
    ]
    assert [response.status_code for response in refused] == [403] * 4
    assert all(set(response.json()) == {"detail"} for response in refused)


def test_org_admin_cannot_touch_users_of_another_organisation_fr_12_2(client, accounts, api):
    """FR-12.2, SEC-3: users of another organisation are invisible (404) to an Org Admin."""
    first, second = accounts.organisation("First"), accounts.organisation("Second")
    headers = api.headers_for(accounts.user(Role.ORG_ADMIN, first.org_id).email)
    stranger = accounts.user(Role.REVIEWER, second.org_id)
    assert client.post(f"/users/{stranger.user_id}/deactivation", headers=headers).status_code == 404
    assert stranger.email not in [row["email"] for row in client.get("/users", headers=headers).json()]


def test_org_admin_cannot_deactivate_themselves_fr_13_5(client, accounts, api):
    """FR-13.5: the signed-in Org Admin cannot lock themselves out."""
    organisation = accounts.organisation()
    admin = accounts.user(Role.ORG_ADMIN, organisation.org_id)
    response = client.post(f"/users/{admin.user_id}/deactivation", headers=api.headers_for(admin.email))
    assert response.status_code == 409


def test_user_list_shows_status_and_last_sign_in_fr_13_1(client, accounts, api):
    """FR-13.1: the user table shows role, account state and last sign-in."""
    organisation = accounts.organisation()
    admin = accounts.user(Role.ORG_ADMIN, organisation.org_id)
    rows = {row["email"]: row for row in client.get("/users", headers=api.headers_for(admin.email)).json()}
    assert rows[admin.email]["status"] == "active"
    assert rows[admin.email]["last_active_at"] is not None
