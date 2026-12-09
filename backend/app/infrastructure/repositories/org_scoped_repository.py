"""Base class that scopes every query by org_id (FR-12.2, SEC-3)."""

import uuid
from typing import Any, ClassVar, Generic, TypeVar

from sqlalchemy import ColumnElement, Select, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.domain.base import Base

_ENTITY = TypeVar("_ENTITY", bound=Base)


class OrgScopedRepository(Generic[_ENTITY]):
    """Data access in which every SELECT is filtered by the caller's organisation.

    Subclasses name their entity in `_model` and, when the entity has no
    org_id column, the joins in `_path` that lead to one (for example
    rfp_sections -> rfp_documents -> projects). Because `_select()` always
    applies the filter, a query of another organisation's rows returns nothing
    and `get()` answers 404. Implements FR-12.2, SEC-3.
    """

    _model: ClassVar[type[Base]]
    _path: ClassVar[tuple[tuple[type[Base], ColumnElement[bool]], ...]] = ()

    def __init__(self, session: Session, org_id: uuid.UUID) -> None:
        """Bind the repository to a session and an organisation."""
        self._session = session
        self._org_id = org_id

    @property
    def org_id(self) -> uuid.UUID:
        """The organisation every query is limited to."""
        return self._org_id

    def get(self, entity_id: Any) -> _ENTITY:
        """Return the entity with primary key `entity_id` in this organisation, or raise NotFoundError."""
        primary_key = self._model.__mapper__.primary_key[0]
        entity = self._session.scalars(self._select().where(primary_key == entity_id)).first()
        if entity is None:
            raise NotFoundError(f"{self._model.__name__} not found.")
        return entity

    def add(self, entity: _ENTITY) -> _ENTITY:
        """Stage a new entity for insertion."""
        self._session.add(entity)
        return entity

    def _select(self, *columns: Any) -> Select:
        statement = select(*(columns or (self._model,)))
        for target, on_clause in self._path:
            statement = statement.join(target, on_clause)
        owner = self._path[-1][0] if self._path else self._model
        return statement.where(owner.org_id == self._org_id)
