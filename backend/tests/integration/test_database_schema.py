"""M1: the migrated schema matches the data dictionary and its database-level rules."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

PHASE_ONE_TABLES = {
    "organisations",
    "users",
    "projects",
    "project_members",
    "rfp_documents",
    "rfp_sections",
    "extracted_entities",
    "requirements",
    "constraints",
    "checklist_items",
    "proposed_models",
    "compliance_matrices",
    "matrix_models",
    "compliance_rows",
    "audit_logs",
    "ai_usage",
    "tasks",
    "notifications",
}


def test_only_phase_one_tables_exist(session) -> None:
    """M1, Module 17: exactly the eighteen Phase-1 tables of Table 3.7 are created (tasks, notifications: I83)."""
    names = set(
        session.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename <> 'alembic_version'")
        ).scalars()
    )
    assert names == PHASE_ONE_TABLES


def test_fr_15_4_application_role_cannot_update_or_delete_audit_logs(session) -> None:
    """FR-15.4, REL-2: audit_logs is insert-only for the application role at database level."""
    session.execute(
        text(
            "INSERT INTO audit_logs (org_id, user_id, user_name, action_type, details_json) "
            "VALUES (gen_random_uuid(), gen_random_uuid(), 'tester', 'RFP_UPLOAD', '{}')"
        )
    )
    session.commit()
    for statement in ("UPDATE audit_logs SET user_name = 'x'", "DELETE FROM audit_logs"):
        with pytest.raises(ProgrammingError, match="permission denied"):
            session.execute(text(statement))
        session.rollback()


def test_fr_9_3_projects_have_gin_index_on_search_vector(session) -> None:
    """FR-9.3, PER-5: the tsvector column is indexed with GIN."""
    definition = session.execute(
        text("SELECT indexdef FROM pg_indexes WHERE tablename='projects' AND indexname='ix_projects_search_vector'")
    ).scalar_one()
    assert "USING gin (search_vector)" in definition


def test_fr_13_1_role_enum_has_exactly_five_roles(session) -> None:
    """FR-13.1: role_enum holds exactly the five fixed roles."""
    labels = session.execute(text("SELECT unnest(enum_range(NULL::role_enum))::text")).scalars().all()
    assert labels == ["super_admin", "org_admin", "presales_engineer", "reviewer", "read_only"]


def test_fr_1_10_req_code_unique_per_project(session) -> None:
    """FR-1.10: req_code is unique within a project."""
    constraint = session.execute(
        text("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'uq_requirements_project_req_code'")
    ).scalar_one()
    assert constraint == "UNIQUE (project_id, req_code)"
