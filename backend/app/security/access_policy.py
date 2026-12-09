"""RBAC enforcement (FR-13.1, SEC-1)."""

from app.core.errors import PermissionDeniedError
from app.domain.permission import Permission
from app.domain.user import User


class AccessPolicy:
    """Refuses an action, with 403 and no data, when the user's role lacks the permission.

    Implements FR-13.1, SEC-1.
    """

    def require(self, user: User, permission: Permission) -> None:
        """Raise PermissionDeniedError unless `user` may perform `permission`."""
        if not user.has_permission(permission):
            raise PermissionDeniedError("Your role does not allow this action.")
