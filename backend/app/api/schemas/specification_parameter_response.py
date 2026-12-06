"""One specification parameter (W-13)."""

from typing import Any

from pydantic import BaseModel


class SpecificationParameterResponse(BaseModel):
    """Label, value, unit, datasheet page, extraction confidence and confirmation. Implements FR-3.2."""

    key: str
    label: str
    value: float | bool | str
    unit: str | None
    page: int | None
    confidence: str | None
    is_confirmed: bool
    is_optional: bool

    @classmethod
    def of(cls, key: str, entry: dict[str, Any]) -> "SpecificationParameterResponse":
        """Build the response from a stored parameter entry."""
        return cls(
            key=key,
            label=entry["label"],
            value=entry["value"],
            unit=entry.get("unit"),
            page=entry.get("page"),
            confidence=entry.get("confidence"),
            is_confirmed=bool(entry.get("is_confirmed")),
            is_optional=bool(entry.get("is_optional")),
        )
