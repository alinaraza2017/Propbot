"""Helper that maps a Python StrEnum to a named PostgreSQL enum type."""

from enum import StrEnum

from sqlalchemy import Enum


class EnumColumn:
    """Builds SQLAlchemy enum types that store the enum values, not the member names.

    Used for role_enum, status_enum, category_enum and req_status_enum of the
    data dictionary (Tables 3.7 to 3.9).
    """

    @staticmethod
    def of(enum_class: type[StrEnum], type_name: str) -> Enum:
        """Return the column type for `enum_class` named `type_name` in PostgreSQL."""
        return Enum(
            enum_class,
            name=type_name,
            values_callable=lambda members: [member.value for member in members],
            validate_strings=True,
        )
