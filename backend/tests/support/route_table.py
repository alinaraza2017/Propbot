"""Reads the permission each API route declares, from FastAPI's dependency tree."""

import inspect
import uuid

from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

from app.domain.permission import Permission

AUTHENTICATED = "authenticated"
PUBLIC = "public"
_PATH_VALUES = {"folder": "RFP", "file_name": "file.pdf", "parameter_key": "throughput"}


class RouteTable:
    """Lists every route of the application with the access it requires (SEC-1 review)."""

    def __init__(self, app: FastAPI) -> None:
        """Collect the API routes of `app`."""
        self._routes = [route for route in app.routes if isinstance(route, APIRoute)]

    def access(self) -> dict[tuple[str, str], str]:
        """(method, path) -> required permission, AUTHENTICATED (signed in only) or PUBLIC."""
        return {
            (method, route.path): self._access_of(route.dependant) for route in self._routes for method in route.methods
        }

    def guarded(self) -> list[tuple[str, APIRoute, str]]:
        """(method, route, permission) of every route that requires a permission."""
        table = self.access()
        return [
            (method, route, table[(method, route.path)])
            for route in self._routes
            for method in route.methods
            if table[(method, route.path)] not in (AUTHENTICATED, PUBLIC)
        ]

    @staticmethod
    def url(route: APIRoute, project_id: uuid.UUID) -> str:
        """The route's path with `project_id` and a placeholder for every other path parameter."""
        values = {
            param.name: project_id if param.name == "project_id" else _PATH_VALUES.get(param.name, uuid.uuid4())
            for param in route.dependant.path_params
        }
        return route.path.format(**values)

    def _access_of(self, dependant: Dependant) -> str:
        found = self._requirements(dependant)
        permissions = sorted(found - {AUTHENTICATED})
        if permissions:
            return permissions[0] if len(permissions) == 1 else "+".join(permissions)
        return AUTHENTICATED if found else PUBLIC

    def _requirements(self, dependant: Dependant) -> set[str]:
        found: set[str] = set()
        call = dependant.call
        if getattr(call, "__qualname__", "").startswith("require.<locals>"):
            found.add(Permission(inspect.getclosurevars(call).nonlocals["permission"]).value)
        if getattr(call, "__name__", "") == "get_current_user":
            found.add(AUTHENTICATED)
        for sub_dependant in dependant.dependencies:
            found |= self._requirements(sub_dependant)
        return found
