"""SQLAlchemy type for persisted enums."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from sqlalchemy import Integer
from sqlalchemy.types import TypeDecorator

from oenum import PersistedOEnum

if TYPE_CHECKING:
    from sqlalchemy.engine import Dialect


def _is_persisted_enum(value: object) -> bool:
    """Return whether a value is a persisted enum class."""
    return isinstance(value, type) and issubclass(value, PersistedOEnum)


class SQLEnum[EnumT: PersistedOEnum](TypeDecorator[EnumT]):
    """Store a PersistedOEnum member as its integer ordinal."""

    impl = Integer
    cache_ok = True

    def __init__(self, enum_class: type[EnumT]) -> None:
        """Configure the persisted enum class.

        Raises:
            TypeError: If the class is not a PersistedOEnum subclass.
        """
        if not _is_persisted_enum(enum_class):
            msg = "enum_class must be a PersistedOEnum subclass"
            raise TypeError(msg)
        self.enum_class = enum_class
        super().__init__()

    @staticmethod
    def map(
        *enum_classes: type[PersistedOEnum],
    ) -> dict[type[PersistedOEnum], SQLEnum[PersistedOEnum]]:
        """Build a SQLAlchemy type annotation map for persisted enum classes.

        Returns:
            A mapping from each enum class to its SQLAlchemy type.
        """
        return {enum_class: SQLEnum(enum_class) for enum_class in enum_classes}

    @property
    @override
    def python_type(self) -> type[EnumT]:
        return self.enum_class

    @override
    def process_bind_param(self, value: EnumT | None, dialect: Dialect) -> int | None:
        if value is None:
            return None
        if not isinstance(value, self.enum_class):
            msg = f"bind value must be a {self.enum_class.__name__} member or None"
            raise TypeError(msg)
        return value.value

    @override
    def process_result_value(
        self,
        value: int | None,
        dialect: Dialect,
    ) -> EnumT | None:
        if value is None:
            return None
        return self.enum_class(value)
