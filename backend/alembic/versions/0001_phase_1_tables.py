"""Phase-1 tables of the Chapter 3 data dictionary, GIN search index and role grants (D14)

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.core.settings import get_settings

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Apply this revision."""
    op.create_table(
        "audit_logs",
        sa.Column("log_id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("user_name", sa.String(length=120), nullable=False),
        sa.Column("action_type", sa.String(length=40), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("project_name", sa.String(length=200), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("details_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("log_id", name=op.f("pk_audit_logs")),
    )
    op.create_index(op.f("ix_audit_logs_org_id"), "audit_logs", ["org_id"], unique=False)
    op.create_index(op.f("ix_audit_logs_project_id"), "audit_logs", ["project_id"], unique=False)
    op.create_table(
        "organisations",
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("logo_path", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("org_id", name=op.f("pk_organisations")),
    )
    op.create_table(
        "projects",
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("telecom_client", sa.String(length=120), nullable=False),
        sa.Column("status", sa.Enum("active", "submitted", "won", "lost", name="status_enum"), nullable=False),
        sa.Column("closing_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("search_vector", postgresql.TSVECTOR(), nullable=True),
        sa.ForeignKeyConstraint(["org_id"], ["organisations.org_id"], name=op.f("fk_projects_org_id_organisations")),
        sa.PrimaryKeyConstraint("project_id", name=op.f("pk_projects")),
    )
    op.create_index(op.f("ix_projects_org_id"), "projects", ["org_id"], unique=False)
    op.create_index("ix_projects_search_vector", "projects", ["search_vector"], unique=False, postgresql_using="gin")
    op.create_table(
        "users",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column(
            "role",
            sa.Enum("super_admin", "org_admin", "presales_engineer", "reviewer", "read_only", name="role_enum"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("token_version", sa.Integer(), server_default="0", nullable=False),
        sa.Column("failed_logins", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("first_failed_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["org_id"], ["organisations.org_id"], name=op.f("fk_users_org_id_organisations")),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_table(
        "ai_usage",
        sa.Column("usage_id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("feature", sa.String(length=40), nullable=False),
        sa.Column("model", sa.String(length=60), nullable=False),
        sa.Column("tokens", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["org_id"], ["organisations.org_id"], name=op.f("fk_ai_usage_org_id_organisations")),
        sa.ForeignKeyConstraint(["project_id"], ["projects.project_id"], name=op.f("fk_ai_usage_project_id_projects")),
        sa.PrimaryKeyConstraint("usage_id", name=op.f("pk_ai_usage")),
    )
    op.create_index(op.f("ix_ai_usage_org_id"), "ai_usage", ["org_id"], unique=False)
    op.create_table(
        "compliance_matrices",
        sa.Column("matrix_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.user_id"], name=op.f("fk_compliance_matrices_created_by_users")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.project_id"], name=op.f("fk_compliance_matrices_project_id_projects")
        ),
        sa.PrimaryKeyConstraint("matrix_id", name=op.f("pk_compliance_matrices")),
        sa.UniqueConstraint("project_id", name=op.f("uq_compliance_matrices_project_id")),
    )
    op.create_table(
        "project_members",
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.project_id"], name=op.f("fk_project_members_project_id_projects")
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], name=op.f("fk_project_members_user_id_users")),
        sa.PrimaryKeyConstraint("project_id", "user_id", name=op.f("pk_project_members")),
    )
    op.create_table(
        "proposed_models",
        sa.Column("model_id", sa.UUID(), nullable=False),
        sa.Column("org_id", sa.UUID(), nullable=False),
        sa.Column("vendor", sa.String(length=120), nullable=False),
        sa.Column("model_number", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=120), nullable=False),
        sa.Column("spec_source", sa.String(length=12), nullable=False),
        sa.Column("spec_parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("spec_confirmed", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("datasheet_path", sa.String(length=1000), nullable=True),
        sa.Column("confirmed_by", sa.UUID(), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["confirmed_by"], ["users.user_id"], name=op.f("fk_proposed_models_confirmed_by_users")
        ),
        sa.ForeignKeyConstraint(
            ["org_id"], ["organisations.org_id"], name=op.f("fk_proposed_models_org_id_organisations")
        ),
        sa.PrimaryKeyConstraint("model_id", name=op.f("pk_proposed_models")),
        sa.UniqueConstraint("org_id", "vendor", "model_number", name="uq_proposed_models_org_vendor_model"),
    )
    op.create_index(op.f("ix_proposed_models_org_id"), "proposed_models", ["org_id"], unique=False)
    op.create_table(
        "rfp_documents",
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_type", sa.String(length=10), nullable=False),
        sa.Column("size_mb", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("file_path", sa.String(length=1000), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("client_format", sa.String(length=40), nullable=True),
        sa.Column("delivery_scope", postgresql.ARRAY(sa.String(length=20)), nullable=True),
        sa.Column("parse_status", sa.String(length=12), nullable=False),
        sa.Column("parse_error", sa.Text(), nullable=True),
        sa.Column("closing_date_candidates", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("uploaded_by", sa.UUID(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("classified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.project_id"], name=op.f("fk_rfp_documents_project_id_projects")
        ),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.user_id"], name=op.f("fk_rfp_documents_uploaded_by_users")),
        sa.PrimaryKeyConstraint("document_id", name=op.f("pk_rfp_documents")),
    )
    op.create_index(op.f("ix_rfp_documents_project_id"), "rfp_documents", ["project_id"], unique=False)
    op.create_table(
        "matrix_models",
        sa.Column("matrix_id", sa.UUID(), nullable=False),
        sa.Column("model_id", sa.UUID(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["matrix_id"],
            ["compliance_matrices.matrix_id"],
            name=op.f("fk_matrix_models_matrix_id_compliance_matrices"),
        ),
        sa.ForeignKeyConstraint(
            ["model_id"], ["proposed_models.model_id"], name=op.f("fk_matrix_models_model_id_proposed_models")
        ),
        sa.PrimaryKeyConstraint("matrix_id", "model_id", name=op.f("pk_matrix_models")),
    )
    op.create_table(
        "rfp_sections",
        sa.Column("section_id", sa.UUID(), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("heading", sa.String(length=500), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column(
            "category",
            sa.Enum("technical", "commercial", "financial", "legal", "presales", name="category_enum"),
            nullable=False,
        ),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(
            ["document_id"], ["rfp_documents.document_id"], name=op.f("fk_rfp_sections_document_id_rfp_documents")
        ),
        sa.PrimaryKeyConstraint("section_id", name=op.f("pk_rfp_sections")),
    )
    op.create_index(op.f("ix_rfp_sections_document_id"), "rfp_sections", ["document_id"], unique=False)
    op.create_table(
        "extracted_entities",
        sa.Column("entity_id", sa.UUID(), nullable=False),
        sa.Column("section_id", sa.UUID(), nullable=False),
        sa.Column("entity_type", sa.String(length=30), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["section_id"], ["rfp_sections.section_id"], name=op.f("fk_extracted_entities_section_id_rfp_sections")
        ),
        sa.PrimaryKeyConstraint("entity_id", name=op.f("pk_extracted_entities")),
    )
    op.create_index(op.f("ix_extracted_entities_section_id"), "extracted_entities", ["section_id"], unique=False)
    op.create_table(
        "requirements",
        sa.Column("requirement_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("section_id", sa.UUID(), nullable=True),
        sa.Column("req_code", sa.String(length=12), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("kind", sa.String(length=12), nullable=False),
        sa.Column(
            "status", sa.Enum("proposed", "accepted", "merged", "rejected", name="req_status_enum"), nullable=False
        ),
        sa.Column("is_vague", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("duplicate_of", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("kind IN ('numeric', 'boolean', 'descriptive')", name=op.f("ck_requirements_kind")),
        sa.ForeignKeyConstraint(
            ["duplicate_of"], ["requirements.requirement_id"], name=op.f("fk_requirements_duplicate_of_requirements")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.project_id"], name=op.f("fk_requirements_project_id_projects")
        ),
        sa.ForeignKeyConstraint(
            ["section_id"], ["rfp_sections.section_id"], name=op.f("fk_requirements_section_id_rfp_sections")
        ),
        sa.PrimaryKeyConstraint("requirement_id", name=op.f("pk_requirements")),
        sa.UniqueConstraint("project_id", "req_code", name="uq_requirements_project_req_code"),
    )
    op.create_index(op.f("ix_requirements_project_id"), "requirements", ["project_id"], unique=False)
    op.create_table(
        "checklist_items",
        sa.Column("item_id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("requirement_id", sa.UUID(), nullable=True),
        sa.Column("document_name", sa.String(length=255), nullable=False),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False),
        sa.Column("responsible_team", sa.String(length=20), nullable=False),
        sa.Column("is_collected", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("is_custom", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("source_sentence", sa.Text(), nullable=True),
        sa.Column("file_path", sa.String(length=1000), nullable=True),
        sa.Column("collected_by", sa.UUID(), nullable=True),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["collected_by"], ["users.user_id"], name=op.f("fk_checklist_items_collected_by_users")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"], ["projects.project_id"], name=op.f("fk_checklist_items_project_id_projects")
        ),
        sa.ForeignKeyConstraint(
            ["requirement_id"],
            ["requirements.requirement_id"],
            name=op.f("fk_checklist_items_requirement_id_requirements"),
        ),
        sa.PrimaryKeyConstraint("item_id", name=op.f("pk_checklist_items")),
    )
    op.create_index(op.f("ix_checklist_items_project_id"), "checklist_items", ["project_id"], unique=False)
    op.create_table(
        "compliance_rows",
        sa.Column("row_id", sa.UUID(), nullable=False),
        sa.Column("matrix_id", sa.UUID(), nullable=False),
        sa.Column("requirement_id", sa.UUID(), nullable=False),
        sa.Column("model_id", sa.UUID(), nullable=False),
        sa.Column("rating", sa.String(length=2), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=True),
        sa.Column("match_score", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column("needs_review", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("justification", sa.Text(), nullable=True),
        sa.Column("overridden_by", sa.UUID(), nullable=True),
        sa.Column("overridden_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("rating IN ('FC', 'PC', 'NC')", name=op.f("ck_compliance_rows_rating")),
        sa.CheckConstraint(
            "match_score IS NULL OR (match_score >= 0 AND match_score <= 1)",
            name=op.f("ck_compliance_rows_match_score"),
        ),
        sa.CheckConstraint(
            "overridden_by IS NULL OR justification IS NOT NULL", name=op.f("ck_compliance_rows_justification")
        ),
        sa.ForeignKeyConstraint(
            ["matrix_id"],
            ["compliance_matrices.matrix_id"],
            name=op.f("fk_compliance_rows_matrix_id_compliance_matrices"),
        ),
        sa.ForeignKeyConstraint(
            ["model_id"], ["proposed_models.model_id"], name=op.f("fk_compliance_rows_model_id_proposed_models")
        ),
        sa.ForeignKeyConstraint(
            ["overridden_by"], ["users.user_id"], name=op.f("fk_compliance_rows_overridden_by_users")
        ),
        sa.ForeignKeyConstraint(
            ["requirement_id"],
            ["requirements.requirement_id"],
            name=op.f("fk_compliance_rows_requirement_id_requirements"),
        ),
        sa.PrimaryKeyConstraint("row_id", name=op.f("pk_compliance_rows")),
    )
    op.create_index(op.f("ix_compliance_rows_matrix_id"), "compliance_rows", ["matrix_id"], unique=False)
    op.create_table(
        "constraints",
        sa.Column("requirement_id", sa.UUID(), nullable=False),
        sa.Column("parameter", sa.String(length=120), nullable=False),
        sa.Column("operator", sa.String(length=8), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(
            ["requirement_id"], ["requirements.requirement_id"], name=op.f("fk_constraints_requirement_id_requirements")
        ),
        sa.PrimaryKeyConstraint("requirement_id", name=op.f("pk_constraints")),
    )
    _grant_application_privileges(get_settings().app_db_role)


def downgrade() -> None:
    """Revert this revision."""
    op.drop_table("constraints")
    op.drop_index(op.f("ix_compliance_rows_matrix_id"), table_name="compliance_rows")
    op.drop_table("compliance_rows")
    op.drop_index(op.f("ix_checklist_items_project_id"), table_name="checklist_items")
    op.drop_table("checklist_items")
    op.drop_index(op.f("ix_requirements_project_id"), table_name="requirements")
    op.drop_table("requirements")
    op.drop_index(op.f("ix_extracted_entities_section_id"), table_name="extracted_entities")
    op.drop_table("extracted_entities")
    op.drop_index(op.f("ix_rfp_sections_document_id"), table_name="rfp_sections")
    op.drop_table("rfp_sections")
    op.drop_table("matrix_models")
    op.drop_index(op.f("ix_rfp_documents_project_id"), table_name="rfp_documents")
    op.drop_table("rfp_documents")
    op.drop_index(op.f("ix_proposed_models_org_id"), table_name="proposed_models")
    op.drop_table("proposed_models")
    op.drop_table("project_members")
    op.drop_table("compliance_matrices")
    op.drop_index(op.f("ix_ai_usage_org_id"), table_name="ai_usage")
    op.drop_table("ai_usage")
    op.drop_table("users")
    op.drop_index("ix_projects_search_vector", table_name="projects", postgresql_using="gin")
    op.drop_index(op.f("ix_projects_org_id"), table_name="projects")
    op.drop_table("projects")
    op.drop_table("organisations")
    op.drop_index(op.f("ix_audit_logs_project_id"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_org_id"), table_name="audit_logs")
    op.drop_table("audit_logs")
    for enum_name in ("role_enum", "status_enum", "category_enum", "req_status_enum"):
        op.execute(f"DROP TYPE IF EXISTS {enum_name}")


def _grant_application_privileges(app_role: str) -> None:
    """Give the application role normal table rights, but only INSERT and SELECT on audit_logs (FR-15.4, REL-2)."""
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {app_role}")
    op.execute(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {app_role}")
    op.execute(f"REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM {app_role}")
    op.execute(f"REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON alembic_version FROM {app_role}")
