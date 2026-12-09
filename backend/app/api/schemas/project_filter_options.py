"""Values offered by the vault search filters (W-25, W-47)."""

from pydantic import BaseModel


class ProjectFilterOptions(BaseModel):
    """Telecom clients and equipment types present in the organisation's projects. Implements FR-9.3."""

    telecom_clients: list[str]
    equipment_types: list[str]
