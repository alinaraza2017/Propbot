"""Compliance rows of a matrix (FR-3.3-FR-3.10)."""

import uuid
from typing import ClassVar

from sqlalchemy import delete

from app.core.errors import NotFoundError
from app.domain.compliance_matrix import ComplianceMatrix
from app.domain.compliance_row import ComplianceRow
from app.domain.project import Project
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class ComplianceRowRepository(OrgScopedRepository[ComplianceRow]):
    """Reads and replaces the rows of a matrix. Implements FR-3.10, FR-12.2."""

    _model: ClassVar = ComplianceRow
    _path: ClassVar = (
        (ComplianceMatrix, ComplianceMatrix.matrix_id == ComplianceRow.matrix_id),
        (Project, Project.project_id == ComplianceMatrix.project_id),
    )

    def for_matrix(self, matrix_id: uuid.UUID) -> list[ComplianceRow]:
        """Every row of the matrix."""
        return list(self._session.scalars(self._select().where(ComplianceRow.matrix_id == matrix_id)))

    def in_project(self, project_id: uuid.UUID, row_id: uuid.UUID) -> ComplianceRow:
        """One row of the project's matrix, or NotFoundError."""
        statement = self._select().where(ComplianceRow.row_id == row_id, ComplianceMatrix.project_id == project_id)
        row = self._session.scalars(statement).first()
        if row is None:
            raise NotFoundError("Compliance row not found.")
        return row

    def delete_for(self, matrix_id: uuid.UUID, model_id: uuid.UUID | None = None) -> None:
        """Remove the matrix's rows, or only those of one model (callers check the matrix belongs to the org)."""
        statement = delete(ComplianceRow).where(ComplianceRow.matrix_id == matrix_id)
        if model_id is not None:
            statement = statement.where(ComplianceRow.model_id == model_id)
        self._session.execute(statement)
