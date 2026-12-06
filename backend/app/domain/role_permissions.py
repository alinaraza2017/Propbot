"""Role-to-permission table of the RBAC policy (FR-13.1)."""

from types import MappingProxyType
from typing import Final

from app.domain.permission import Permission
from app.domain.role import Role

_READ: Final = frozenset({Permission.VIEW_PROJECTS, Permission.SEARCH_VAULT})

ROLE_PERMISSIONS: Final = MappingProxyType(
    {
        Role.SUPER_ADMIN: frozenset({Permission.MANAGE_ORGANISATIONS}),
        Role.ORG_ADMIN: _READ
        | {
            Permission.MANAGE_USERS,
            Permission.VIEW_AUDIT_LOG,
            Permission.MANAGE_PROJECT_MEMBERS,
            Permission.SET_PROJECT_STATUS,
        },
        Role.PRESALES_ENGINEER: _READ
        | {
            Permission.CREATE_PROJECT,
            Permission.MANAGE_PROJECT_MEMBERS,
            Permission.SET_PROJECT_STATUS,
            Permission.UPLOAD_RFP,
            Permission.EDIT_RFP_ANALYSIS,
            Permission.MANAGE_CHECKLIST,
            Permission.MANAGE_COMPLIANCE,
        },
        Role.REVIEWER: _READ,
        Role.READ_ONLY: _READ,
    }
)
"""Which role may perform which action (Table 2.1 user classes, SEC-1)."""
