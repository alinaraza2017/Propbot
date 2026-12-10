"""Imports every mapped entity so that the metadata is complete (Alembic, tests)."""

from app.domain.ai_usage import AiUsage
from app.domain.audit_log import AuditLog
from app.domain.base import Base
from app.domain.checklist_item import ChecklistItem
from app.domain.compliance_matrix import ComplianceMatrix
from app.domain.compliance_row import ComplianceRow
from app.domain.constraint import Constraint
from app.domain.extracted_entity import ExtractedEntity
from app.domain.matrix_model import MatrixModel
from app.domain.notification import Notification
from app.domain.organisation import Organisation
from app.domain.project import Project
from app.domain.project_member import ProjectMember
from app.domain.proposed_model import ProposedModel
from app.domain.requirement import Requirement
from app.domain.rfp_document import RFPDocument
from app.domain.rfp_section import RFPSection
from app.domain.task import Task
from app.domain.user import User

__all__ = [
    "AiUsage",
    "AuditLog",
    "Base",
    "ChecklistItem",
    "ComplianceMatrix",
    "ComplianceRow",
    "Constraint",
    "ExtractedEntity",
    "MatrixModel",
    "Notification",
    "Organisation",
    "Project",
    "ProjectMember",
    "ProposedModel",
    "Requirement",
    "RFPDocument",
    "RFPSection",
    "Task",
    "User",
]
