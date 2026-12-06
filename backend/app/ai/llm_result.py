"""Result of a structured extraction call (FR-2.1, OPS-3)."""

from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import BaseModel

_SCHEMA = TypeVar("_SCHEMA", bound=BaseModel)


@dataclass(frozen=True)
class LLMResult(Generic[_SCHEMA]):
    """The parsed object and the tokens the call used. Implements FR-2.1, OPS-3."""

    value: _SCHEMA
    tokens: int
