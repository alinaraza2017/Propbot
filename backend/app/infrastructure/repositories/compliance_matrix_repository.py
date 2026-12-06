"""Compliance matrices and their compared models (FR-3.4, FR-3.8)."""

import uuid
from typing import ClassVar

from sqlalchemy import delete, select

from app.core.errors import NotFoundError
from app.domain.compliance_matrix import ComplianceMatrix
from app.domain.matrix_model import MatrixModel
from app.domain.project import Project
from app.domain.proposed_model import ProposedModel
from app.infrastructure.repositories.org_scoped_repository import OrgScopedRepository


class ComplianceMatrixRepository(OrgScopedRepository[ComplianceMatrix]):
    """One matrix per project and its 1 to 3 models in entry order. Implements FR-3.8, FR-12.2."""

    _model: ClassVar = ComplianceMatrix
    _path: ClassVar = ((Project, Project.project_id == ComplianceMatrix.project_id),)

    def for_project(self, project_id: uuid.UUID) -> ComplianceMatrix | None:
        """The project's matrix, or None before the first model is added."""
        return self._session.scalars(self._select().where(ComplianceMatrix.project_id == project_id)).first()

    def models(self, matrix_id: uuid.UUID) -> list[ProposedModel]:
        """The models compared in the matrix, in the order they were added."""
        statement = (
            select(ProposedModel)
            .join(MatrixModel, MatrixModel.model_id == ProposedModel.model_id)
            .where(MatrixModel.matrix_id == matrix_id, ProposedModel.org_id == self.org_id)
            .order_by(MatrixModel.position)
        )
        return list(self._session.scalars(statement))

    def model_in(self, matrix_id: uuid.UUID, model_id: uuid.UUID) -> ProposedModel:
        """One model of the matrix, or NotFoundError."""
        model = next((model for model in self.models(matrix_id) if model.model_id == model_id), None)
        if model is None:
            raise NotFoundError("The model is not part of this compliance matrix.")
        return model

    def next_position(self, matrix_id: uuid.UUID) -> int:
        """Position for a newly added model (after the existing ones)."""
        positions = self._session.scalars(select(MatrixModel.position).where(MatrixModel.matrix_id == matrix_id))
        return max(positions, default=0) + 1

    def remove_model(self, matrix_id: uuid.UUID, model_id: uuid.UUID) -> None:
        """Take a model out of the matrix (its rows are removed by the caller)."""
        self._session.execute(
            delete(MatrixModel).where(MatrixModel.matrix_id == matrix_id, MatrixModel.model_id == model_id)
        )
