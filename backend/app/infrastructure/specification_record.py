"""One model read from a specification import file (D10)."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SpecificationRecord:
    """Vendor, model number, category and parameter rows of one model. Implements FR-3.2."""

    vendor: str
    model_number: str
    category: str
    parameters: list[dict[str, Any]] = field(default_factory=list)
