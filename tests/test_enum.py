from __future__ import annotations

from enum import auto as stdlib_auto
from typing import assert_type

import pytest

from oenum import OEnum, PersistedOEnum, auto, define


class Direction(OEnum):
    """Example enum with automatic ordinals."""

    NORTH = auto()
    SOUTH = auto()
    EAST = auto()
    WEST = define(desc="Where the Elves sailed.")


class Category(PersistedOEnum):
    """Example enum with explicit ordinals and aliases."""

    UNKNOWN = 0
    FRUIT = define(1, desc="Edible fruit.", aliases=("produce", "fresh fruit"))
    GREEN_BEAN = 2
    VEGETABLE = define(3, aliases="lettuce")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (" PRODUCE ", Category.FRUIT),
        ("fresh fruit", Category.FRUIT),
        (" green bean ", Category.GREEN_BEAN),
        (" LETTUCE ", Category.VEGETABLE),
    ],
)
def test_lookup_normalized_name_or_alias(value: str, expected: Category) -> None:
    result = Category(value)

    assert result is expected


def test_value_explicit_member() -> None:
    assert Category.FRUIT.value == 1


def test_desc_explicit_member() -> None:
    assert Category.FRUIT.desc == "Edible fruit."


def test_desc_generated_from_name() -> None:
    assert Category.GREEN_BEAN.desc == "Green bean"


def test_heading_generated_from_name() -> None:
    assert Category.GREEN_BEAN.heading == "Green bean"


def test_heading_sentence_cases_pretty_name_and_preserves_acronyms() -> None:
    class PrettyNames(OEnum):
        """Declare members with custom pretty names."""

        API_SETTINGS = 1
        MANAGE_API_KEYS = 2
        ALL_CAPS = 3

        @property
        def pretty(self) -> str:
            return {
                "API_SETTINGS": "API Settings",
                "MANAGE_API_KEYS": "Manage API Keys",
                "ALL_CAPS": "ALL CAPS",
            }[self.name]

    assert PrettyNames.API_SETTINGS.heading == "API settings"
    assert PrettyNames.MANAGE_API_KEYS.heading == "Manage API keys"
    assert PrettyNames.ALL_CAPS.heading == "ALL CAPS"


def test_heading_preserves_explicit_acronym_and_is_independent_of_desc() -> None:
    class Settings(OEnum):
        """Declare settings labels."""

        API_KEY = define(desc="Credential used by the service.", heading="API key")

    assert Settings.API_KEY.heading == "API key"
    assert Settings.API_KEY.desc == "Credential used by the service."


def test_heading_is_available_on_persisted_enum() -> None:
    class SettingState(PersistedOEnum):
        """Declare persisted settings labels."""

        API_KEY = define(1, heading="API key")

    assert SettingState.API_KEY.heading == "API key"


def test_empty_heading_override_is_preserved() -> None:
    class HiddenHeading(OEnum):
        """Declare a member with an intentionally empty heading."""

        ITEM = define(heading="")

    assert not HiddenHeading.ITEM.heading


def test_all_descriptions_uses_public_names() -> None:
    result = Category.all_descriptions()

    assert_type(result, dict[str, str])
    assert result == {
        "unknown": "Unknown",
        "fruit": "Edible fruit.",
        "green_bean": "Green bean",
        "vegetable": "Vegetable",
    }
    assert list(result) == [member.public for member in Category]


def test_all_descriptions_with_explicit_false_uses_public_names() -> None:
    result = Category.all_descriptions(raw_keys=False)

    assert_type(result, dict[str, str])
    assert result == {
        "unknown": "Unknown",
        "fruit": "Edible fruit.",
        "green_bean": "Green bean",
        "vegetable": "Vegetable",
    }


def test_all_descriptions_can_use_raw_member_keys() -> None:
    result = Category.all_descriptions(raw_keys=True)

    assert_type(result, dict[Category, str])
    assert result == {
        Category.UNKNOWN: "Unknown",
        Category.FRUIT: "Edible fruit.",
        Category.GREEN_BEAN: "Green bean",
        Category.VEGETABLE: "Vegetable",
    }
    assert list(result) == list(Category)
    assert all(isinstance(key, Category) for key in result)


def test_all_descriptions_for_oenum_uses_public_names() -> None:
    result = Direction.all_descriptions()

    assert result == {
        "north": "North",
        "south": "South",
        "east": "East",
        "west": "Where the Elves sailed.",
    }


def test_all_descriptions_for_oenum_uses_raw_member_keys() -> None:
    result = Direction.all_descriptions(raw_keys=True)

    assert_type(result, dict[Direction, str])
    assert result == {
        Direction.NORTH: "North",
        Direction.SOUTH: "South",
        Direction.EAST: "East",
        Direction.WEST: "Where the Elves sailed.",
    }


@pytest.mark.parametrize(
    ("raw_keys", "expected_keys"),
    [
        (False, ["north", "south", "east", "west"]),
        (True, [Direction.NORTH, Direction.SOUTH, Direction.EAST, Direction.WEST]),
    ],
)
def test_all_descriptions_with_runtime_flag(
    raw_keys: bool,
    expected_keys: list[str] | list[Direction],
) -> None:
    result = Direction.all_descriptions(raw_keys=raw_keys)

    assert_type(result, dict[str, str] | dict[Direction, str])
    assert list(result) == expected_keys
    assert list(result.values()) == [
        "North",
        "South",
        "East",
        "Where the Elves sailed.",
    ]


@pytest.mark.parametrize("raw_keys", [False, True])
def test_all_descriptions_for_empty_enum(raw_keys: bool) -> None:
    class Empty(OEnum):
        """An enum without members."""

    assert Empty.all_descriptions(raw_keys=raw_keys) == {}


def test_pretty_multiword_name() -> None:
    assert Category.GREEN_BEAN.pretty == "Green Bean"


def test_public_multiword_name() -> None:
    assert Category.GREEN_BEAN.public == "green_bean"


def test_equality_integer_value() -> None:
    assert Category.FRUIT == 1


def test_equality_string_name() -> None:
    assert Category.FRUIT != "fruit"


def test_hash_integer_value() -> None:
    result = hash(Category.FRUIT)

    assert result == hash(1)


def test_iteration_declared_order() -> None:
    result = list(Category)

    assert result == [
        Category.UNKNOWN,
        Category.FRUIT,
        Category.GREEN_BEAN,
        Category.VEGETABLE,
    ]


@pytest.mark.parametrize("value", ["missing", 99, None])
def test_lookup_invalid_value(value: object) -> None:
    with pytest.raises(ValueError, match="is not a valid"):
        Category(value)


def test_duplicate_canonical_values() -> None:
    with pytest.raises(ValueError, match="duplicate values"):

        class Duplicate(PersistedOEnum):  # pyright: ignore[reportUnusedClass]
            """Declare duplicate ordinals."""

            ONE = 1
            TWO = define(1, desc="different")


@pytest.mark.parametrize(
    ("left", "right"),
    [("FOO BAR", "foo_bar"), ("other", "OTHER")],
)
def test_ambiguous_normalized_aliases(left: str, right: str) -> None:
    with pytest.raises(ValueError, match="ambiguous"):

        class Ambiguous(OEnum):  # pyright: ignore[reportUnusedClass]
            """Declare ambiguous aliases."""

            FIRST = define(1, aliases=(left,))
            SECOND = define(2, aliases=(right,))


def test_alias_collision_with_member_name() -> None:
    with pytest.raises(ValueError, match="ambiguous"):

        class NameCollision(OEnum):  # pyright: ignore[reportUnusedClass]
            """Declare an alias that collides with a member name."""

            FIRST = define(1, aliases=("second",))
            SECOND = 2


@pytest.mark.parametrize("alias", ["", " \t\n "])
def test_empty_normalized_alias_is_rejected(alias: str) -> None:
    with pytest.raises(ValueError, match="empty enum alias"):

        class InvalidAlias(OEnum):  # pyright: ignore[reportUnusedClass]
            """Declare an empty alias."""

            FIRST = define(1, aliases=alias)


@pytest.mark.parametrize("base", [OEnum, PersistedOEnum])
@pytest.mark.parametrize("value", [True, False])
@pytest.mark.parametrize("wrapped", [True, False])
def test_boolean_ordinals_are_rejected(
    base: type[OEnum | PersistedOEnum],
    value: bool,
    wrapped: bool,
) -> None:
    with pytest.raises(TypeError, match="booleans"):

        class InvalidBoolean(base):  # pyright: ignore[reportUnusedClass, reportGeneralTypeIssues, reportUntypedBaseClass]
            """Declare a boolean ordinal."""

            FIRST = define(value) if wrapped else value


@pytest.mark.parametrize("value", [True, False])
@pytest.mark.parametrize("wrapped", [True, False])
def test_boolean_before_auto_is_rejected(value: bool, wrapped: bool) -> None:
    with pytest.raises(TypeError, match="booleans"):

        class InvalidBeforeAuto(OEnum):  # pyright: ignore[reportUnusedClass]
            """Declare a boolean before an automatic ordinal."""

            FIRST = define(value) if wrapped else value
            SECOND = auto()


def test_non_integer_canonical_value_is_rejected() -> None:
    with pytest.raises(TypeError, match="integers"):

        class Invalid(OEnum):  # pyright: ignore[reportUnusedClass]
            """Declare a non-integer ordinal."""

            FIRST = "first value"


def test_redundant_alias_same_member() -> None:
    class Redundant(OEnum):
        """Declare redundant aliases for one member."""

        FIRST = define(1, aliases=(" FIRST ", "first"))

    result = Redundant("FIRST")

    assert result is Redundant.FIRST


def test_lookup_automatic_member_by_name() -> None:
    result = Direction("north")

    assert result is Direction.NORTH


def test_desc_implicit_definition() -> None:
    assert Direction.WEST.desc == "Where the Elves sailed."


def test_doc_explicit_member_remains_available_through_dunder_doc() -> None:
    assert Category.FRUIT.__doc__ == "Edible fruit."


def test_doc_generated_from_name_remains_available_through_dunder_doc() -> None:
    assert Category.GREEN_BEAN.__doc__ == "Green bean"


def test_auto_values_are_unique() -> None:
    values = {member.value for member in Direction}

    assert len(values) == 4


def test_iteration_automatic_members() -> None:
    result = list(Direction)

    assert result == [
        Direction.NORTH,
        Direction.SOUTH,
        Direction.EAST,
        Direction.WEST,
    ]


class Mixed(OEnum):
    """Mix explicit and automatic ordinals."""

    FIRST = define(4, aliases="start")
    SECOND = auto()
    THIRD = define(desc="Third member")
    FOURTH = auto()
    FIFTH = define(auto(), aliases="last")


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (Mixed.FIRST, 4),
        (Mixed.SECOND, 5),
        (Mixed.THIRD, 6),
        (Mixed.FOURTH, 7),
        (Mixed.FIFTH, 8),
    ],
)
def test_automatic_ordinals_after_metadata(member: Mixed, value: int) -> None:
    assert member.value == value


def test_implicit_definition_after_automatic_values() -> None:
    class RuntimeMixed(OEnum):
        """Mix automatic declarations at runtime."""

        FIRST = auto()
        SECOND = define(desc="Second member")
        THIRD = auto()
        FOURTH = define(auto())

    assert [member.value for member in RuntimeMixed] == [1, 2, 3, 4]


def test_auto_is_standard_library_type() -> None:
    assert auto is stdlib_auto


def test_auto_rejects_preceding_noninteger() -> None:
    with pytest.raises(TypeError, match="integers"):

        class InvalidBeforeAuto(OEnum):  # pyright: ignore[reportUnusedClass]
            """Declare a non-integer before an automatic ordinal."""

            FIRST = "bad"
            SECOND = auto()


def test_persisted_enum_rejects_auto() -> None:
    with pytest.raises(TypeError, match="auto"):

        class AutomaticPersisted(PersistedOEnum):  # pyright: ignore[reportUnusedClass]
            """Declare an automatic persisted ordinal."""

            FIRST = auto()


def test_persisted_enum_rejects_implicit_define_value() -> None:
    with pytest.raises(TypeError, match=r"FIRST.*explicit ordinal"):

        class MissingOrdinal(PersistedOEnum):  # pyright: ignore[reportUnusedClass]
            """Declare a persisted member without an ordinal."""

            FIRST = define(desc="First")


def test_persisted_enum_rejects_auto_in_define() -> None:
    with pytest.raises(TypeError, match=r"FIRST.*explicit ordinal"):

        class WrappedAutomatic(PersistedOEnum):  # pyright: ignore[reportUnusedClass]
            """Wrap an automatic persisted ordinal in metadata."""

            FIRST = define(auto())


class Lookup(OEnum):
    """Declare a member named like the internal lookup table."""

    _lookup = 1
    OTHER = define(2, aliases="second")


@pytest.mark.parametrize(
    ("value", "expected"),
    [("_lookup", Lookup.__members__["_lookup"]), ("second", Lookup.OTHER)],
)
def test_lookup_member_does_not_collide_with_internal_lookup(
    value: str,
    expected: Lookup,
) -> None:
    assert Lookup(value) is expected
