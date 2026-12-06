"""ProposedModel entity with its Specification (Figure 3.23, table proposed_models)."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.base import Base
from app.domain.spec_source import SpecSource
from app.domain.specification import Specification


class ProposedModel(Base):
    """An OEM model proposed for an equipment category; its Specification is the spec_parameters JSONB.

    Implements FR-3.1, FR-3.2, FR-3.8.
    """

    __tablename__ = "proposed_models"
    __table_args__ = (UniqueConstraint("org_id", "vendor", "model_number", name="uq_proposed_models_org_vendor_model"),)

    model_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organisations.org_id"), nullable=False, index=True)
    vendor: Mapped[str] = mapped_column(String(120), nullable=False)
    model_number: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    spec_source: Mapped[str] = mapped_column(String(12), nullable=False)
    spec_parameters: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    spec_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    datasheet_path: Mapped[str | None] = mapped_column(String(1000))
    confirmed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.user_id"))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def get_specification(self) -> Specification:
        """Return the specification of this model. Implements FR-3.2."""
        return Specification(SpecSource(self.spec_source), self.spec_parameters)

    def store_specification(self, specification: Specification, user_id: uuid.UUID, now: datetime) -> None:
        """Save an edited specification; it counts as confirmed only when every parameter is. Implements FR-3.2."""
        self.spec_parameters = specification.parameters
        self.spec_confirmed = specification.is_confirmed
        self.confirmed_by = user_id if self.spec_confirmed else None
        self.confirmed_at = now if self.spec_confirmed else None

    @property
    def display_name(self) -> str:
        """Vendor and model number, e.g. "Cisco C9300-48P"."""
        return f"{self.vendor} {self.model_number}"

    @property
    def is_from_database(self) -> bool:
        """True when the specification comes from the internal specification database (FR-3.2)."""
        return self.spec_source == SpecSource.DATABASE

    def attach_datasheet(self, datasheet_path: str, parameters: dict) -> None:
        """Replace the specification by parameters extracted from an uploaded datasheet; they start unconfirmed.

        Implements FR-3.2.
        """
        self.spec_source = SpecSource.DATASHEET
        self.datasheet_path = datasheet_path
        self.spec_parameters = parameters
        self.spec_confirmed = False
        self.confirmed_by = None
        self.confirmed_at = None
