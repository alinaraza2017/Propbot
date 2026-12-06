"""The five fixed roles (FR-13.1)."""

from enum import StrEnum


class Role(StrEnum):
    """Enumeration of the five fixed roles. Implements FR-13.1, SEC-1."""

    SUPER_ADMIN = "super_admin"
    ORG_ADMIN = "org_admin"
    PRESALES_ENGINEER = "presales_engineer"
    REVIEWER = "reviewer"
    READ_ONLY = "read_only"
