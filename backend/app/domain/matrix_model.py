"""Models compared in a compliance matrix (table matrix_models)."""

import uuid

from sqlalchemy import ForeignKey, SmallInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base


class MatrixModel(Base):
    """Links one of the 1 to 3 compared models to a matrix. Implements FR-3.8."""

    __tablename__ = "matrix_models"

    matrix_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("compliance_matrices.matrix_id"), primary_key=True)
    model_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("proposed_models.model_id"), primary_key=True)
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
