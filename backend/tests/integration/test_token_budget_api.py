"""Monthly OpenAI token budget through the API (OPS-3)."""

from zoneinfo import ZoneInfo

from app.domain.ai_usage import AiUsage
from app.domain.role import Role
from app.domain.token_budget import TokenBudget
from tests.integration.test_checklist_api import _project_with_rfp


def test_org_admins_are_emailed_at_eighty_percent_ops_3(client, accounts, api, container, outbox):
    """OPS-3: the call that brings usage to 80 % emails every active Org Admin once."""
    container.token_budget = TokenBudget(500, 0.8, ZoneInfo("Asia/Karachi"))
    project_id, headers, engineer = _project_with_rfp(client, accounts, api, container)
    admin = accounts.user(Role.ORG_ADMIN, engineer.org_id)
    assert client.post(f"/projects/{project_id}/checklist", headers=headers).status_code == 200
    warning = outbox.last_to(admin.email)
    assert "420 of its 500" in warning.body
    assert [sent.address for sent in outbox.outbox] == [admin.email]


def test_ai_requests_are_refused_at_one_hundred_percent_but_other_functions_work_ops_3(
    client, accounts, api, container, session
):
    """OPS-3: at 100 % a new AI request gets 429 with a clear message; non-AI endpoints stay available."""
    container.token_budget = TokenBudget(400, 0.8, ZoneInfo("Asia/Karachi"))
    project_id, headers, engineer = _project_with_rfp(client, accounts, api, container)
    session.add(AiUsage(org_id=engineer.org_id, feature="checklist_extraction", model="gpt-4o-mini", tokens=400))
    session.commit()
    refused = client.post(f"/projects/{project_id}/checklist", headers=headers)
    assert refused.status_code == 429
    assert "monthly AI token budget" in refused.json()["detail"]
    assert client.get(f"/projects/{project_id}", headers=headers).status_code == 200
    assert container.llm_client.prompts == []


def test_budget_is_counted_per_organisation_ops_3(client, accounts, api, container, session):
    """OPS-3, FR-12.2: another organisation's usage does not count against this one."""
    container.token_budget = TokenBudget(400, 0.8, ZoneInfo("Asia/Karachi"))
    other = accounts.organisation("Other Org")
    session.add(AiUsage(org_id=other.org_id, feature="checklist_extraction", model="gpt-4o-mini", tokens=5000))
    session.commit()
    project_id, headers, _ = _project_with_rfp(client, accounts, api, container)
    assert client.post(f"/projects/{project_id}/checklist", headers=headers).status_code == 200
