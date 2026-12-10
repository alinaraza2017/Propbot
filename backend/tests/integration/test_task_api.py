"""Bid tasks and in-app alerts through the API (Module 17, W-44-W-46)."""

from datetime import UTC, datetime, timedelta

from app.domain.audit_log import AuditLog
from app.domain.checklist_item import ChecklistItem
from app.domain.role import Role
from app.domain.task import Task
from app.domain.team import Team
from app.services.audit_service import SYSTEM_USER_NAME
from app.services.task_deadline_check import TaskDeadlineCheck

CLOSING = datetime.now(UTC).replace(microsecond=0) + timedelta(days=40)


class _FixedClock:
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now(self) -> datetime:
        return self._now


def _team(accounts, api):
    org_id = accounts.organisation().org_id
    engineer = accounts.user(Role.PRESALES_ENGINEER, org_id)
    admin = accounts.user(Role.ORG_ADMIN, org_id)
    return engineer, admin, api.headers_for(engineer.email), api.headers_for(admin.email)


def _project_with_checklist(projects, session, engineer, names=("Bid security", "Company profile")):
    project = projects.project(engineer, "Metro Core", "Telco A")
    for name in names:
        session.add(ChecklistItem.create(project.project_id, name, True, Team.PRESALES))
    session.commit()
    return project.project_id


def _set_closing(client, project_id, headers, closing=CLOSING):
    response = client.put(
        f"/projects/{project_id}/closing-date", json={"closing_date": closing.isoformat()}, headers=headers
    )
    assert response.status_code == 200, response.text


def _tasks(client, project_id, headers):
    response = client.get(f"/projects/{project_id}/tasks", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _audit_actions(session, project_id):
    return [log.action_type for log in session.query(AuditLog).filter_by(project_id=project_id)]


def test_confirmed_closing_date_creates_a_task_per_checklist_item_fr_17_1(client, accounts, api, projects, session):
    """FR-17.1: confirming the closing date creates one Pending task per checklist item, due 14 days before."""
    engineer, _, headers, _ = _team(accounts, api)
    project_id = _project_with_checklist(projects, session, engineer)
    assert _tasks(client, project_id, headers) == []
    _set_closing(client, project_id, headers)
    tasks = _tasks(client, project_id, headers)
    assert sorted(task["title"] for task in tasks) == ["Bid security", "Company profile"]
    assert {task["status"] for task in tasks} == {"pending"}
    assert all(task["is_generated"] for task in tasks)
    assert {datetime.fromisoformat(task["due_date"]) for task in tasks} == {CLOSING - timedelta(days=14)}
    _set_closing(client, project_id, headers, CLOSING + timedelta(days=1))
    assert len(_tasks(client, project_id, headers)) == 2


def test_close_deadline_moves_due_date_to_midpoint_and_custom_items_get_tasks_fr_17_1(
    client, accounts, api, projects, session
):
    """FR-17.1: a passed computed date becomes the midpoint of now and closing; a later custom item gets a task."""
    engineer, _, headers, _ = _team(accounts, api)
    project_id = _project_with_checklist(projects, session, engineer, ("Bid security",))
    closing = datetime.now(UTC) + timedelta(days=4)
    _set_closing(client, project_id, headers, closing)
    due_date = datetime.fromisoformat(_tasks(client, project_id, headers)[0]["due_date"])
    assert closing - timedelta(days=2, minutes=5) < due_date < closing - timedelta(days=1, hours=23)
    custom = {"document_name": "Power of attorney", "is_mandatory": True, "responsible_team": "finance"}
    assert client.post(f"/projects/{project_id}/checklist/items", json=custom, headers=headers).status_code == 200
    assert "Power of attorney" in {task["title"] for task in _tasks(client, project_id, headers)}


def test_engineer_and_org_admin_create_assign_and_edit_tasks_fr_17_2(client, accounts, api, projects, session):
    """FR-17.2: manual task, assignment, due date and status changes; invalid moves and assignees are refused."""
    engineer, admin, engineer_headers, admin_headers = _team(accounts, api)
    reviewer = accounts.user(Role.REVIEWER, engineer.org_id)
    project_id = _project_with_checklist(projects, session, engineer, ())
    due = (CLOSING - timedelta(days=20)).isoformat()
    body = {"title": "Prepare BOQ draft", "due_date": due, "assignee_id": str(engineer.user_id)}
    created = client.post(f"/projects/{project_id}/tasks", json=body, headers=admin_headers)
    assert created.status_code == 200, created.text
    task = created.json()[0]
    assert (task["assignee_name"], task["is_generated"], task["status"]) == (engineer.name, False, "pending")
    url = f"/projects/{project_id}/tasks/{task['task_id']}"
    later = (CLOSING - timedelta(days=10)).isoformat()
    update = {"assignee_id": str(admin.user_id), "due_date": later, "status": "in_progress"}
    task = client.put(url, json=update, headers=engineer_headers).json()[0]
    assert (task["assignee_name"], task["status"]) == (admin.name, "in_progress")
    assert datetime.fromisoformat(task["due_date"]) == datetime.fromisoformat(later)
    assert client.put(url, json={**update, "status": "pending"}, headers=engineer_headers).status_code == 409
    to_reviewer = {**update, "assignee_id": str(reviewer.user_id)}
    assert client.put(url, json=to_reviewer, headers=engineer_headers).status_code == 422
    assignees = client.get("/tasks/assignees", headers=engineer_headers).json()
    assert {person["name"] for person in assignees} == {engineer.name, admin.name}


def test_tasks_per_project_and_per_engineer_with_overdue_highlight_fr_17_3(client, accounts, api, projects, session):
    """FR-17.3: tasks per project (optionally per engineer) and per engineer across projects; past due is flagged."""
    engineer, _, headers, _ = _team(accounts, api)
    first = _project_with_checklist(projects, session, engineer, ())
    second = projects.project(engineer, "Branch Network", "Telco B").project_id
    past = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    mine = {"title": "Collect bank guarantee", "due_date": past, "assignee_id": str(engineer.user_id)}
    client.post(f"/projects/{first}/tasks", json=mine, headers=headers)
    client.post(f"/projects/{second}/tasks", json={**mine, "title": "Site survey"}, headers=headers)
    client.post(
        f"/projects/{second}/tasks", json={"title": "Unassigned", "due_date": CLOSING.isoformat()}, headers=headers
    )
    engineer_view = client.get("/tasks", headers=headers).json()
    assert {(task["project_name"], task["title"]) for task in engineer_view} == {
        ("Metro Core", "Collect bank guarantee"),
        ("Branch Network", "Site survey"),
    }
    assert all(task["is_overdue"] for task in engineer_view)
    filtered = client.get(f"/projects/{second}/tasks?assignee_id={engineer.user_id}", headers=headers).json()
    assert [task["title"] for task in filtered] == ["Site survey"]
    unassigned = [task for task in _tasks(client, second, headers) if task["title"] == "Unassigned"]
    assert not unassigned[0]["is_overdue"]


def test_assignment_and_daily_check_send_in_app_alerts_fr_17_4(client, accounts, api, projects, session, container):
    """FR-17.4: assignment, due-soon and overdue alerts appear in the assignee's alert center, once each."""
    engineer, admin, engineer_headers, admin_headers = _team(accounts, api)
    project_id = _project_with_checklist(projects, session, engineer, ())
    now = datetime.now(UTC)
    for title, due in (("Overdue task", now - timedelta(hours=2)), ("Due soon task", now + timedelta(days=1))):
        body = {"title": title, "due_date": due.isoformat(), "assignee_id": str(engineer.user_id)}
        client.post(f"/projects/{project_id}/tasks", json=body, headers=admin_headers)
    check = TaskDeadlineCheck(container.database, _FixedClock(now), timedelta(days=2))
    assert check.run() == (1, 1)
    assert check.run() == (0, 0)
    center = client.get("/notifications", headers=engineer_headers).json()
    events = sorted(alert["event_type"] for alert in center["alerts"])
    assert events == ["task_assigned", "task_assigned", "task_due_soon", "task_overdue"]
    assert center["unread_count"] == 4
    assert {alert["link"] for alert in center["alerts"]} == {f"/projects/{project_id}/tasks"}
    assert {alert["project_name"] for alert in center["alerts"]} == {"Metro Core"}
    statuses = {task["title"]: task["status"] for task in _tasks(client, project_id, engineer_headers)}
    assert statuses == {"Overdue task": "overdue", "Due soon task": "pending"}
    first = center["alerts"][0]["notification_id"]
    assert client.put(f"/notifications/{first}/read", headers=admin_headers).status_code == 404
    read = client.put(f"/notifications/{first}/read", headers=engineer_headers).json()
    assert read["unread_count"] == 3
    assert client.get("/notifications", headers=admin_headers).json() == {"unread_count": 0, "alerts": []}


def test_task_creation_assignment_and_status_changes_are_audited_fr_17_5(
    client, accounts, api, projects, session, container
):
    """FR-17.5: generated and manual creation, assignment, due-date and status changes are in the audit log."""
    engineer, admin, headers, _ = _team(accounts, api)
    project_id = _project_with_checklist(projects, session, engineer, ("Bid security",))
    _set_closing(client, project_id, headers)
    task = _tasks(client, project_id, headers)[0]
    update = {"assignee_id": str(admin.user_id), "due_date": CLOSING.isoformat(), "status": "in_progress"}
    client.put(f"/projects/{project_id}/tasks/{task['task_id']}", json=update, headers=headers)
    past = {"title": "Late task", "due_date": (datetime.now(UTC) - timedelta(days=1)).isoformat()}
    client.post(f"/projects/{project_id}/tasks", json=past, headers=headers)
    container.task_deadline_check.run()
    actions = _audit_actions(session, project_id)
    for action in ("TASK_CREATION", "TASK_ASSIGNMENT", "TASK_DUE_DATE_CHANGE", "TASK_STATUS_CHANGE"):
        assert action in actions
    assert actions.count("TASK_CREATION") == 2
    system = session.query(AuditLog).filter_by(project_id=project_id, user_name=SYSTEM_USER_NAME).one()
    assert system.details_json == {"task": "Late task", "to": "overdue"}
    assert session.query(Task).count() == 2


def test_another_organisation_cannot_see_or_change_tasks_fr_12_2(client, accounts, api, projects, session):
    """FR-12.2: tasks and assignees of another organisation are never visible."""
    engineer, _, headers, _ = _team(accounts, api)
    project_id = _project_with_checklist(projects, session, engineer)
    _set_closing(client, project_id, headers)
    outsider = accounts.user(Role.PRESALES_ENGINEER, accounts.organisation("Other").org_id)
    outsider_headers = api.headers_for(outsider.email)
    assert client.get(f"/projects/{project_id}/tasks", headers=outsider_headers).status_code == 404
    assert client.get(f"/tasks?assignee_id={engineer.user_id}", headers=outsider_headers).json() == []
    body = {"title": "x", "due_date": CLOSING.isoformat(), "assignee_id": str(engineer.user_id)}
    own_project = projects.project(outsider, "Own", "Telco C").project_id
    assert client.post(f"/projects/{own_project}/tasks", json=body, headers=outsider_headers).status_code == 404
