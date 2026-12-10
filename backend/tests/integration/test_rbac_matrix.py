"""RBAC and organisation scoping of every API endpoint (SEC-1, SEC-3, FR-12.2, FR-13.1)."""

import pytest

from app.domain.permission import Permission
from app.domain.role import Role
from app.domain.role_permissions import ROLE_PERMISSIONS
from tests.support.route_table import AUTHENTICATED, PUBLIC, RouteTable

_PROJECT = "/projects/{project_id}"
_COMPLIANCE = f"{_PROJECT}/compliance"
_MODEL = f"{_COMPLIANCE}/models/{{model_id}}"

EXPECTED_ACCESS = {
    ("GET", "/health"): PUBLIC,
    ("POST", "/auth/login"): PUBLIC,
    ("POST", "/auth/forgot-password"): PUBLIC,
    ("POST", "/auth/reset-password"): PUBLIC,
    ("POST", "/auth/invitation"): PUBLIC,
    ("POST", "/auth/activate"): PUBLIC,
    ("GET", "/auth/me"): AUTHENTICATED,
    ("GET", "/organisations"): Permission.MANAGE_ORGANISATIONS,
    ("POST", "/organisations"): Permission.MANAGE_ORGANISATIONS,
    ("GET", "/organisations/{org_id}/logo"): Permission.MANAGE_ORGANISATIONS,
    ("GET", "/users"): Permission.MANAGE_USERS,
    ("POST", "/users/invitations"): Permission.MANAGE_USERS,
    ("POST", "/users/{user_id}/invitation"): Permission.MANAGE_USERS,
    ("POST", "/users/{user_id}/deactivation"): Permission.MANAGE_USERS,
    ("GET", "/audit-logs"): Permission.VIEW_AUDIT_LOG,
    ("GET", "/audit-logs/action-types"): Permission.VIEW_AUDIT_LOG,
    ("GET", "/audit-logs/export.csv"): Permission.VIEW_AUDIT_LOG,
    ("POST", "/projects"): f"{Permission.CREATE_PROJECT}+{Permission.UPLOAD_RFP}",
    ("GET", "/projects"): Permission.SEARCH_VAULT,
    ("GET", "/projects/filter-options"): Permission.SEARCH_VAULT,
    ("GET", _PROJECT): Permission.VIEW_PROJECTS,
    ("PUT", f"{_PROJECT}/status"): Permission.SET_PROJECT_STATUS,
    ("GET", f"{_PROJECT}/timeline"): Permission.VIEW_PROJECT_TIMELINE,
    ("GET", f"{_PROJECT}/rfp"): Permission.VIEW_PROJECTS,
    ("POST", f"{_PROJECT}/rfp/parsing"): Permission.EDIT_RFP_ANALYSIS,
    ("GET", f"{_PROJECT}/rfp/sections"): Permission.VIEW_PROJECTS,
    ("PUT", f"{_PROJECT}/rfp/sections/{{section_id}}/category"): Permission.EDIT_RFP_ANALYSIS,
    ("PUT", f"{_PROJECT}/closing-date"): Permission.EDIT_RFP_ANALYSIS,
    ("GET", f"{_PROJECT}/requirements"): Permission.VIEW_PROJECTS,
    ("PUT", f"{_PROJECT}/requirements/{{requirement_id}}/status"): Permission.EDIT_RFP_ANALYSIS,
    ("PUT", f"{_PROJECT}/requirements/{{requirement_id}}/text"): Permission.EDIT_RFP_ANALYSIS,
    ("POST", f"{_PROJECT}/requirements/merge"): Permission.EDIT_RFP_ANALYSIS,
    ("GET", f"{_PROJECT}/checklist"): Permission.VIEW_PROJECTS,
    ("POST", f"{_PROJECT}/checklist"): Permission.MANAGE_CHECKLIST,
    ("POST", f"{_PROJECT}/checklist/items"): Permission.MANAGE_CHECKLIST,
    ("PUT", f"{_PROJECT}/checklist/items/{{item_id}}/mandatory"): Permission.MANAGE_CHECKLIST,
    ("POST", f"{_PROJECT}/checklist/items/{{item_id}}/collection"): Permission.MANAGE_CHECKLIST,
    ("GET", _COMPLIANCE): Permission.VIEW_PROJECTS,
    ("POST", f"{_COMPLIANCE}/models"): Permission.MANAGE_COMPLIANCE,
    ("DELETE", _MODEL): Permission.MANAGE_COMPLIANCE,
    ("POST", f"{_MODEL}/datasheet"): Permission.MANAGE_COMPLIANCE,
    ("PUT", f"{_MODEL}/parameters/{{parameter_key}}"): Permission.MANAGE_COMPLIANCE,
    ("POST", f"{_MODEL}/confirmation"): Permission.MANAGE_COMPLIANCE,
    ("POST", f"{_COMPLIANCE}/runs"): Permission.MANAGE_COMPLIANCE,
    ("PUT", f"{_COMPLIANCE}/rows/{{row_id}}/rating"): Permission.MANAGE_COMPLIANCE,
    ("POST", f"{_COMPLIANCE}/export"): Permission.MANAGE_COMPLIANCE,
    ("GET", f"{_PROJECT}/vault"): Permission.VIEW_PROJECTS,
    ("GET", f"{_PROJECT}/vault/{{folder}}"): Permission.VIEW_PROJECTS,
    ("GET", f"{_PROJECT}/vault/{{folder}}/{{file_name}}"): Permission.VIEW_PROJECTS,
    ("GET", f"{_PROJECT}/tasks"): Permission.VIEW_PROJECTS,
    ("POST", f"{_PROJECT}/tasks"): Permission.MANAGE_TASKS,
    ("PUT", f"{_PROJECT}/tasks/{{task_id}}"): Permission.MANAGE_TASKS,
    ("GET", "/tasks"): Permission.VIEW_PROJECTS,
    ("GET", "/tasks/assignees"): Permission.MANAGE_TASKS,
    ("GET", "/notifications"): AUTHENTICATED,
    ("PUT", "/notifications/{notification_id}/read"): AUTHENTICATED,
}


def _grants(role: Role, access: str) -> bool:
    return all(Permission(name) in ROLE_PERMISSIONS[role] for name in access.split("+"))


@pytest.fixture
def role_headers(accounts, api):
    """Signed-in headers of one user per role; the four organisation roles share one organisation."""
    org_id = accounts.organisation().org_id
    return {
        role: api.headers_for(accounts.user(role, None if role == Role.SUPER_ADMIN else org_id).email) for role in Role
    }


def test_every_endpoint_declares_the_reviewed_access_sec_1(client):
    """SEC-1: the access rule of every route matches the reviewed table; a new route must be added here."""
    assert RouteTable(client.app).access() == {key: str(value) for key, value in EXPECTED_ACCESS.items()}


def test_every_role_without_the_permission_gets_403_and_no_data_sec_1_fr_13_1(client, role_headers, projects, accounts):
    """SEC-1, FR-13.1: for every guarded endpoint, each of the five roles is refused (403, no data) or let through."""
    owner = accounts.user(Role.PRESALES_ENGINEER, accounts.organisation("Owner Org").org_id)
    project_id = projects.project(owner, "Metro Core", "Telco A").project_id
    for method, route, access in RouteTable(client.app).guarded():
        url = RouteTable.url(route, project_id)
        for role, headers in role_headers.items():
            response = client.request(method, url, headers=headers)
            if _grants(role, access):
                assert response.status_code != 403, (method, url, role)
            else:
                assert (response.status_code, list(response.json())) == (403, ["detail"]), (method, url, role)


def test_another_organisations_project_is_never_visible_fr_12_2_sec_3(client, accounts, api, projects):
    """FR-12.2, SEC-3: every project endpoint answers 404 for a project of another organisation.

    Endpoints with a required request body answer 422 to the empty test request before the lookup; their
    organisation scoping is covered by the feature tests.
    """
    owner = accounts.user(Role.PRESALES_ENGINEER, accounts.organisation("Owner Org").org_id)
    project_id = projects.project(owner, "Metro Core", "Telco A").project_id
    outsiders = {
        role: api.headers_for(accounts.user(role, accounts.organisation(f"Other {role}").org_id).email)
        for role in (Role.ORG_ADMIN, Role.PRESALES_ENGINEER)
    }
    for method, route, access in RouteTable(client.app).guarded():
        if "{project_id}" not in route.path:
            continue
        for role, headers in outsiders.items():
            if _grants(role, access):
                response = client.request(method, RouteTable.url(route, project_id), headers=headers)
                expected = 422 if any(param.required for param in route.dependant.body_params) else 404
                assert response.status_code == expected, (method, route.path, role, response.status_code)
