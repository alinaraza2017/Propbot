"""Kinds of entity found in RFP sections (FR-1.4)."""

from enum import StrEnum


class EntityType(StrEnum):
    """Equipment names, quantities, protocol names and specification values. Implements FR-1.4."""

    EQUIPMENT = "EQUIPMENT"
    QUANTITY = "QUANTITY"
    PROTOCOL = "PROTOCOL"
    SPEC_VALUE = "SPEC_VALUE"
