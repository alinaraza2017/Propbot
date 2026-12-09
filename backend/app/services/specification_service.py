"""Proposed models and their specifications (Figure 3.30, alt fragment; D10)."""

import uuid

from sqlalchemy.orm import Session

from app.ai.datasheet_parameter_extractor import DatasheetParameterExtractor
from app.core.clock import Clock
from app.core.errors import ConflictError, ValidationFailedError
from app.domain.audit_action import AuditAction
from app.domain.compliance_matrix import ComplianceMatrix
from app.domain.matrix_model import MatrixModel
from app.domain.project import Project
from app.domain.proposed_model import ProposedModel
from app.domain.spec_source import SpecSource
from app.domain.unit_table import UnitTable
from app.domain.user import User
from app.domain.vault_folder import VaultFolder
from app.infrastructure.file_vault import FileVault
from app.infrastructure.repositories.compliance_matrix_repository import ComplianceMatrixRepository
from app.infrastructure.repositories.compliance_row_repository import ComplianceRowRepository
from app.infrastructure.repositories.project_repository import ProjectRepository
from app.infrastructure.repositories.proposed_model_repository import ProposedModelRepository
from app.security.file_kind import FileKind
from app.security.upload_validator import UploadValidator
from app.services.audit_service import AuditService
from app.services.audited_upload_validator import AuditedUploadValidator

DATASHEET_FILE_KINDS = frozenset({FileKind.PDF})


class SpecificationService:
    """Adds up to the configured number of models to a project's matrix, loads their specification from the
    internal database or extracts it from an uploaded datasheet, and records the engineer's confirmation.

    Follows Figure 3.30: loadFromDatabase() | extractFromDatasheet(file), then
    confirm(user). Implements FR-3.1, FR-3.2, FR-3.8, SEC-9.
    """

    def __init__(
        self,
        session: Session,
        actor: User,
        extractor: DatasheetParameterExtractor,
        unit_table: UnitTable,
        validator: UploadValidator,
        vault: FileVault,
        clock: Clock,
        max_models: int,
    ) -> None:
        """Bind the service to the request's session, the signed-in user and its collaborators."""
        self._session = session
        self._actor = actor
        self._extractor = extractor
        self._unit_table = unit_table
        self._validator = AuditedUploadValidator(session, actor, validator)
        self._vault = vault
        self._clock = clock
        self._max_models = max_models
        self._projects = ProjectRepository(session, actor.org_id)
        self._matrices = ComplianceMatrixRepository(session, actor.org_id)
        self._models = ProposedModelRepository(session, actor.org_id)
        self._audit = AuditService(session)

    def add_model(self, project_id: uuid.UUID, vendor: str, model_number: str, category: str) -> ProposedModel:
        """Add a proposed model to the matrix; a model of the internal database brings its specification
        (loadFromDatabase), any other model waits for a datasheet. Implements FR-3.1, FR-3.2, FR-3.8.
        """
        project = self._projects.get(project_id)
        matrix = self._matrices.for_project(project_id) or self._new_matrix(project)
        models = self._matrices.models(matrix.matrix_id)
        if len(models) >= self._max_models:
            raise ConflictError(f"At most {self._max_models} models can be compared at once.")
        model = self._models.find(vendor, model_number) or self._models.add(
            ProposedModel(
                org_id=project.org_id,
                vendor=vendor.strip(),
                model_number=model_number.strip(),
                category=category.strip(),
                spec_source=SpecSource.DATASHEET,
                spec_parameters={},
                spec_confirmed=False,
            )
        )
        if any(existing.model_id == model.model_id for existing in models):
            raise ConflictError(f"{model.display_name} is already in this compliance matrix.")
        self._session.flush()
        self._session.add(
            MatrixModel(
                matrix_id=matrix.matrix_id,
                model_id=model.model_id,
                position=self._matrices.next_position(matrix.matrix_id),
            )
        )
        self._session.commit()
        return model

    def remove_model(self, project_id: uuid.UUID, model_id: uuid.UUID) -> None:
        """Take a model and its rows out of the matrix; the model stays in the database. Implements FR-3.8."""
        matrix = self._matrix(project_id)
        self._matrices.model_in(matrix.matrix_id, model_id)
        ComplianceRowRepository(self._session, self._actor.org_id).delete_for(matrix.matrix_id, model_id)
        self._matrices.remove_model(matrix.matrix_id, model_id)
        self._session.commit()

    def upload_datasheet(
        self, project_id: uuid.UUID, model_id: uuid.UUID, file_name: str, content: bytes
    ) -> ProposedModel:
        """Extract the parameter table from an OEM datasheet (extractFromDatasheet); every parameter starts
        unconfirmed. Implements FR-3.2, SEC-9.
        """
        project = self._projects.get(project_id)
        model = self._editable_model(project_id, model_id)
        accepted = self._validator.validate(file_name, content, DATASHEET_FILE_KINDS, project)
        parameters = self._extractor.extract(accepted.content)
        if not parameters:
            raise ValidationFailedError(
                "No specification parameters could be read from this datasheet. Upload a datasheet with a "
                "specification table or 'parameter: value' lines."
            )
        path = self._vault.save(
            project.org_id, project.project_id, VaultFolder.DRAFTS, accepted.file_name, accepted.content
        )
        model.attach_datasheet(path, {key: parameter.to_entry() for key, parameter in parameters.items()})
        self._session.commit()
        return model

    def update_parameter(
        self, project_id: uuid.UUID, model_id: uuid.UUID, key: str, value: str, unit: str | None
    ) -> ProposedModel:
        """Correct an extracted value ("Edit value", W-13); it must be confirmed again. Implements FR-3.2."""
        model = self._editable_model(project_id, model_id)
        known_unit = self._unit_table.unit_of(unit) if unit else None
        if unit and known_unit is None:
            raise ValidationFailedError(f"Unknown unit '{unit}'.")
        specification = model.get_specification()
        specification.update_parameter(key, self._typed(value), known_unit.symbol if known_unit else None)
        model.store_specification(specification, self._actor.user_id, self._clock.now())
        self._session.commit()
        return model

    def confirm(self, project_id: uuid.UUID, model_id: uuid.UUID, parameter_keys: list[str] | None) -> ProposedModel:
        """Confirm the listed parameters, or all of them (confirm(user)). Implements FR-3.2."""
        model = self._editable_model(project_id, model_id)
        specification = model.get_specification()
        if parameter_keys is None:
            specification.confirm()
        for key in parameter_keys or []:
            specification.confirm_parameter(key)
        model.store_specification(specification, self._actor.user_id, self._clock.now())
        self._audit.record(
            self._actor,
            AuditAction.SPECIFICATION_CONFIRMED,
            {
                "model": model.display_name,
                "confirmed_parameters": parameter_keys or sorted(specification.parameters),
                "specification_confirmed": model.spec_confirmed,
            },
            self._projects.get(project_id),
        )
        self._session.commit()
        return model

    def _new_matrix(self, project: Project) -> ComplianceMatrix:
        matrix = ComplianceMatrix(project_id=project.project_id, created_by=self._actor.user_id)
        self._session.add(matrix)
        self._session.flush()
        return matrix

    def _matrix(self, project_id: uuid.UUID) -> ComplianceMatrix:
        self._projects.get(project_id)
        matrix = self._matrices.for_project(project_id)
        if matrix is None:
            raise ConflictError("Add a proposed model first.")
        return matrix

    def _editable_model(self, project_id: uuid.UUID, model_id: uuid.UUID) -> ProposedModel:
        model = self._matrices.model_in(self._matrix(project_id).matrix_id, model_id)
        if model.is_from_database:
            # Database specifications are maintained by the import command (D10), not per project.
            raise ConflictError("This specification comes from the internal specification database.")
        return model

    @staticmethod
    def _typed(value: str) -> float | str:
        text = value.strip()
        try:
            return float(text.replace(",", ""))
        except ValueError:
            return text
