"""Sign-in, lockout, rate limit, activation, reset and deactivation through the API (Module 13)."""

from app.domain.audit_action import AuditAction
from app.domain.audit_log import AuditLog
from app.domain.role import Role
from tests.support.account_factory import DEFAULT_PASSWORD

NEW_PASSWORD = "NewPassword456"


def test_login_issues_token_and_me_returns_permissions_fr_13_4(client, accounts, api):
    """FR-13.4: a valid sign-in returns a bearer token accepted by protected endpoints."""
    organisation = accounts.organisation()
    user = accounts.user(Role.PRESALES_ENGINEER, organisation.org_id)
    response = client.get("/auth/me", headers=api.headers_for(user.email))
    assert response.status_code == 200
    assert response.json()["role"] == "presales_engineer"
    assert "upload_rfp" in response.json()["permissions"]


def test_login_records_audit_event_fr_15_1(client, accounts, api, session):
    """FR-15.1: every sign-in is recorded in the audit log."""
    organisation = accounts.organisation()
    user = accounts.user(Role.REVIEWER, organisation.org_id)
    api.headers_for(user.email)
    actions = session.query(AuditLog.action_type).filter(AuditLog.user_id == user.user_id).all()
    assert (AuditAction.USER_LOGIN.value,) in actions


def test_protected_endpoint_without_token_is_401_sec_2(client):
    """SEC-2: protected endpoints refuse requests without a valid token."""
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_wrong_password_is_rejected_with_generic_message_fr_13_4(client, accounts):
    """FR-13.4: a wrong password does not reveal whether the account exists."""
    organisation = accounts.organisation()
    user = accounts.user(Role.REVIEWER, organisation.org_id)
    wrong = client.post("/auth/login", json={"email": user.email, "password": "WrongPass999"})
    unknown = client.post("/auth/login", json={"email": "nobody@example.com", "password": "WrongPass999"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"]


def test_five_failures_lock_the_account_sec_7(client, accounts, session):
    """SEC-7: five failed sign-ins within 15 minutes lock the account, even for the right password."""
    organisation = accounts.organisation()
    user = accounts.user(Role.REVIEWER, organisation.org_id)
    for _ in range(5):
        client.post("/auth/login", json={"email": user.email, "password": "WrongPass999"})
    locked = client.post("/auth/login", json={"email": user.email, "password": DEFAULT_PASSWORD})
    assert locked.status_code == 423
    actions = session.query(AuditLog.action_type).filter(AuditLog.user_id == user.user_id).all()
    assert (AuditAction.ACCOUNT_LOCKED.value,) in actions


def test_sign_in_requests_are_rate_limited_per_ip_sec_8(client, settings):
    """SEC-8: more than the configured number of sign-in requests per minute returns 429."""
    body = {"email": "nobody@example.com", "password": "WrongPass999"}
    statuses = [
        client.post("/auth/login", json=body).status_code for _ in range(settings.auth_rate_limit_per_minute + 1)
    ]
    assert statuses[-1] == 429
    assert set(statuses[:-1]) == {401}


def test_deactivation_revokes_existing_token_fr_13_5(client, accounts, api):
    """FR-13.5: after deactivation the user's earlier token is rejected on its next use."""
    organisation = accounts.organisation()
    admin = accounts.user(Role.ORG_ADMIN, organisation.org_id)
    engineer = accounts.user(Role.PRESALES_ENGINEER, organisation.org_id)
    engineer_headers = api.headers_for(engineer.email)
    response = client.post(f"/users/{engineer.user_id}/deactivation", headers=api.headers_for(admin.email))
    assert response.status_code == 200
    assert response.json()["status"] == "deactivated"
    assert client.get("/auth/me", headers=engineer_headers).status_code == 401
    relogin = client.post("/auth/login", json={"email": engineer.email, "password": DEFAULT_PASSWORD})
    assert relogin.status_code == 401


def test_invitation_activation_and_first_sign_in_fr_13_2(client, accounts, api, outbox):
    """FR-13.2: an invited user activates the account through the emailed link and can sign in."""
    organisation = accounts.organisation("Acme Telecom")
    admin = accounts.user(Role.ORG_ADMIN, organisation.org_id)
    invite = {"name": "Sara Khan", "email": "sara@example.com", "role": "reviewer"}
    response = client.post("/users/invitations", json=invite, headers=api.headers_for(admin.email))
    assert response.status_code == 201
    assert response.json()["user"]["status"] == "pending"
    token = outbox.last_to("sara@example.com").token
    details = client.post("/auth/invitation", json={"token": token})
    assert details.json()["organisation_name"] == "Acme Telecom"
    weak = client.post("/auth/activate", json={"token": token, "password": "short"})
    assert weak.status_code == 422
    assert client.post("/auth/activate", json={"token": token, "password": NEW_PASSWORD}).status_code == 200
    assert client.post("/auth/activate", json={"token": token, "password": NEW_PASSWORD}).status_code == 401
    assert api.headers_for("sara@example.com", NEW_PASSWORD)


def test_resend_invalidates_the_previous_link_fr_13_2(client, accounts, api, outbox):
    """FR-13.2: a resent invitation replaces the earlier link."""
    organisation = accounts.organisation()
    headers = api.headers_for(accounts.user(Role.ORG_ADMIN, organisation.org_id).email)
    created = client.post(
        "/users/invitations", json={"name": "Ali", "email": "ali@example.com", "role": "read_only"}, headers=headers
    )
    first_token = outbox.last_to("ali@example.com").token
    client.post(f"/users/{created.json()['user']['user_id']}/invitation", headers=headers)
    second_token = outbox.last_to("ali@example.com").token
    assert client.post("/auth/activate", json={"token": first_token, "password": NEW_PASSWORD}).status_code == 401
    assert client.post("/auth/activate", json={"token": second_token, "password": NEW_PASSWORD}).status_code == 200


def test_super_admin_role_cannot_be_invited_fr_13_1(client, accounts, api):
    """FR-13.1: an Org Admin cannot create a Super Admin."""
    organisation = accounts.organisation()
    headers = api.headers_for(accounts.user(Role.ORG_ADMIN, organisation.org_id).email)
    body = {"name": "Eve", "email": "eve@example.com", "role": "super_admin"}
    assert client.post("/users/invitations", json=body, headers=headers).status_code == 422


def test_password_reset_link_works_once_fr_13_6(client, accounts, outbox):
    """FR-13.6: the emailed reset link sets a new password and cannot be reused."""
    organisation = accounts.organisation()
    user = accounts.user(Role.REVIEWER, organisation.org_id)
    assert client.post("/auth/forgot-password", json={"email": user.email}).status_code == 200
    token = outbox.last_to(user.email).token
    assert client.post("/auth/reset-password", json={"token": token, "password": NEW_PASSWORD}).status_code == 200
    assert client.post("/auth/reset-password", json={"token": token, "password": "Another789x"}).status_code == 401
    assert client.post("/auth/login", json={"email": user.email, "password": NEW_PASSWORD}).status_code == 200


def test_forgot_password_for_unknown_address_sends_nothing_fr_13_6(client, outbox):
    """FR-13.6: the answer is the same for unknown addresses and no email is sent."""
    response = client.post("/auth/forgot-password", json={"email": "ghost@example.com"})
    assert response.status_code == 200
    assert outbox.outbox == []
