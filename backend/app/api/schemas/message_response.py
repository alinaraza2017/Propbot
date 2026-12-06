"""Plain confirmation message."""

from pydantic import BaseModel


class MessageResponse(BaseModel):
    """A short message the web app shows as a green confirmation."""

    message: str
