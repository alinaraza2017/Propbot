"""Details shown on the activation screen (W-04)."""

from pydantic import BaseModel


class InvitationResponse(BaseModel):
    """Who was invited and to which organisation. Implements FR-13.2."""

    name: str
    email: str
    organisation_name: str
