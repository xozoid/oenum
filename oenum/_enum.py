"""Enum classes with explicit lookup aliases and unique values."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum as StdEnum
from enum import EnumType, auto, unique
from enum import IntEnum as StdIntEnum
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    Literal,
    Self,
    TypeVar,
    cast,
    overload,
    override,
)

if TYPE_CHECKING:
    from collections.abc import Iterable
    from enum import _EnumDict  # pyright: ignore[reportPrivateUsage]


@dataclass(frozen=True)
class _Definition:
    """Hold an enum member's declaration and metadata."""

    value: int | auto | None
    desc: str | None
    heading: str | None
    aliases: frozenset[str]


def define(
    value: int | auto | None = None,
    *,
    desc: str | None = None,
    heading: str | None = None,
    aliases: str | Iterable[str] = (),
) -> int:
    """Declare an ordinal with optional description, heading, and aliases.

    Returns:
        An enum member declaration.
    """
    if isinstance(aliases, str):
        aliases = (aliases,)
    def_ = _Definition(
        value,
        desc,
        heading,
        frozenset(aliases),
    )
    # Enum type checkers infer members from an integer-valued declaration.
    # The runtime declaration is replaced by the metaclass before class creation.
    return cast("int", def_)


def _next_ordinal(start: int, last_values: list[object]) -> int:
    """Resolve the next ordinal from preceding declarations.

    Returns:
        The next ordinal.

    Raises:
        TypeError: If a preceding ordinal is not an integer or is a boolean.
    """
    previous: list[int] = []
    for item in last_values:
        entry = item.value if isinstance(item, _Definition) else item
        if entry is None or isinstance(entry, auto):
            entry = max(previous, default=start - 1) + 1
        if isinstance(entry, bool):
            msg = "enum ordinals must not be booleans"
            raise TypeError(msg)
        if not isinstance(entry, int):
            msg = "enum values must be integers"
            raise TypeError(msg)
        previous.append(entry)
    return max(previous, default=start - 1) + 1


def _reject_persisted_auto(name: str) -> int:
    """Reject automatic ordinals for persisted members.

    Raises:
        TypeError: Always, because persisted ordinals must be explicit.
    """
    msg = (
        f"PersistedOEnum member {name!r} requires an explicit ordinal; "
        "auto() is not allowed"
    )
    raise TypeError(msg)


def _normalize(value: str) -> str:
    """Normalize a name or alias for lookup.

    Returns:
        The normalized string.
    """
    return value.strip().lower().replace(" ", "_")


_MetaT = TypeVar("_MetaT", bound="_EnumType")


class _EnumType(EnumType):
    """Resolve declarations and configure enum metadata at class creation."""

    @override
    def __new__(
        metacls: type[_MetaT],
        cls: str,
        bases: tuple[type, ...],
        classdict: _EnumDict,
        **kwds: Any,
    ) -> _MetaT:
        definitions: dict[str, _Definition] = {}
        # Python 3.12 has no public member_names API. Rebuilding the namespace
        # would rerun Enum's assignment hooks and potentially change auto() values;
        # replace definitions in place without registering the names a second time.
        names: dict[str, object] = classdict.__dict__["_member_names"]
        namespace: dict[str, object] = classdict
        previous: list[object] = []
        persisted = any(issubclass(base, StdIntEnum) for base in bases)
        for name in names:
            value = namespace[name]
            if isinstance(value, _Definition):
                definitions[name] = value
                resolved = value.value
                if resolved is None or isinstance(resolved, auto):
                    if persisted:
                        msg = f"Persisted member {name!r} requires an explicit ordinal"
                        raise TypeError(msg)
                    resolved = _next_ordinal(1, previous)
                dict[str, object].__setitem__(namespace, name, resolved)
                value = resolved
            if isinstance(value, bool):
                msg = "enum ordinals must not be booleans"
                raise TypeError(msg)
            if not isinstance(value, int):
                msg = "enum values must be integers"
                raise TypeError(msg)
            previous.append(value)
        enum_class = super().__new__(metacls, cls, bases, classdict, **kwds)
        _configure(cast("type[OEnum]", enum_class), definitions)
        return enum_class


def _configure[T: OEnum](
    enum_class: type[T],
    definitions: dict[str, _Definition],
) -> None:
    """Check uniqueness and install member metadata and lookup aliases.

    Raises:
        ValueError: If an alias is empty or ambiguous.
    """
    unique(enum_class)
    lookup: dict[str, T] = {}
    for name, member in enum_class.__members__.items():
        definition = definitions.get(name)
        member.__doc__ = (
            definition.desc
            if definition is not None and definition.desc is not None
            else name.replace("_", " ").capitalize()
        )
        member._oe_heading_override = (  # ruff: ignore[private-member-access]
            definition.heading if definition is not None else None
        )
        keys: list[str] = [name]
        if definition is not None:
            keys.extend(definition.aliases)
        for key in keys:
            normalized = _normalize(key)
            if not normalized:
                msg = f"empty enum alias in {enum_class.__name__}"
                raise ValueError(msg)
            if normalized in lookup and lookup[normalized] is not member:
                msg = f"ambiguous enum lookup {key!r} in {enum_class.__name__}"
                raise ValueError(msg)
            lookup[normalized] = member
    enum_class._oe_lookup = lookup  # ruff: ignore[private-member-access]


class _Mixin:
    """Provide member display names and normalized lookup."""

    if TYPE_CHECKING:

        @property
        def name(self) -> str: ...

        _oe_lookup: ClassVar[dict[str, Self]]
        _oe_heading_override: str | None

    @property
    def public(self) -> str:
        """The lower-case member name."""
        return self.name.lower()

    @property
    def pretty(self) -> str:
        """The title-cased member name with spaces."""
        return self.name.replace("_", " ").title()

    @property
    def desc(self) -> str:
        """The member description."""
        return cast("str", self.__doc__)

    @property
    def heading(self) -> str:
        """The sentence-cased pretty name or its explicit heading."""
        if self._oe_heading_override is not None:
            return self._oe_heading_override
        words = [
            word if word.isupper() else word.lower() for word in self.pretty.split()
        ]
        heading = " ".join(words)
        return heading[:1].upper() + heading[1:]

    @overload
    @classmethod
    def all_descriptions(
        cls,
        *,
        raw_keys: Literal[False] = False,
    ) -> dict[str, str]: ...

    @overload
    @classmethod
    def all_descriptions(cls, *, raw_keys: Literal[True]) -> dict[Self, str]: ...

    @classmethod
    def all_descriptions(
        cls,
        *,
        raw_keys: bool = False,
    ) -> dict[str, str] | dict[Self, str]:
        """Return every member's description, keyed by public name by default.

        Args:
            raw_keys: Use enum members as keys instead of their public names.

        Returns:
            A mapping from each member's public name or member object to its
            description.
        """
        members = cast("Iterable[Self]", cls)
        if raw_keys:
            return {member: member.desc for member in members}
        return {member.public: member.desc for member in members}

    @classmethod
    def _missing_(cls, value: object) -> Self | None:
        if isinstance(value, str):
            return cls._oe_lookup.get(_normalize(value))
        return None


class OEnum(_Mixin, StdEnum, metaclass=_EnumType):
    """An ordinal enum with unique values and normalized string lookup."""

    @staticmethod
    @override
    def _generate_next_value_(
        name: str,
        start: int,
        count: int,
        last_values: list[object],
    ) -> int:
        del name, count
        return _next_ordinal(start, last_values)


class PersistedOEnum(_Mixin, StdIntEnum, metaclass=_EnumType):
    """An integer-compatible enum with explicit ordinals."""

    @staticmethod
    @override
    def _generate_next_value_(
        name: str,
        start: int,
        count: int,
        last_values: list[object],
    ) -> int:
        del start, count, last_values
        return _reject_persisted_auto(name)
