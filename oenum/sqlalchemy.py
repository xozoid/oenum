"""SQLAlchemy type adapter for persisted enums."""

from __future__ import annotations

from enum import IntEnum, StrEnum
from typing import cast, override

from sqlalchemy_kit.types import SQLEnum as KitSQLEnum

from oenum import PersistedOEnum


def _is_persisted_enum(value: object) -> bool:
    """Return whether a value is a persisted enum class."""
    return isinstance(value, type) and issubclass(value, PersistedOEnum)


def _persisted_class(value: object) -> type[PersistedOEnum]:
    """Validate and return a persisted enum class.

    Returns:
        The persisted enum class.

    Raises:
        TypeError: If the class is not a PersistedOEnum subclass.
    """
    if not _is_persisted_enum(value):
        msg = "enum_class must be a PersistedOEnum subclass"
        raise TypeError(msg)
    return cast("type[PersistedOEnum]", value)


class SQLEnum[EnumT: PersistedOEnum](KitSQLEnum[EnumT]):
    """Store a PersistedOEnum member using sqlalchemy-kit enum handling."""

    cache_ok = True

    def __init__(self, enum_class: type[EnumT]) -> None:
        """Configure the persisted enum class.

        Raises:
            TypeError: If the class is not a PersistedOEnum subclass.
        """
        if not _is_persisted_enum(enum_class):
            msg = "enum_class must be a PersistedOEnum subclass"
            raise TypeError(msg)
        self.enum_class: type[EnumT] = enum_class
        super().__init__(enum_class)

    @staticmethod
    @override
    def map[MapEnumT: IntEnum | StrEnum](
        *enum_classes: type[MapEnumT],
    ) -> dict[type[MapEnumT], KitSQLEnum[MapEnumT]]:
        """Build a SQLAlchemy annotation map for persisted enum classes.

        Returns:
            A map from each persisted enum class to its adapter type.
        """
        mapping: dict[type[PersistedOEnum], KitSQLEnum[PersistedOEnum]] = {}
        for candidate in enum_classes:
            persisted_class = _persisted_class(candidate)
            mapping[persisted_class] = SQLEnum(persisted_class)
        return cast("dict[type[MapEnumT], KitSQLEnum[MapEnumT]]", mapping)
