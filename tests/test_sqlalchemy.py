from __future__ import annotations

from enum import IntEnum
from typing import TYPE_CHECKING, cast

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("sqlalchemy_kit")

from sqlalchemy import bindparam, create_engine, select, text
from sqlalchemy.exc import StatementError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from oenum import OEnum, PersistedOEnum, define
from oenum.sqlalchemy import SQLEnum

if TYPE_CHECKING:
    from collections.abc import Iterator

    from sqlalchemy.engine import Connection, Engine
    from sqlalchemy_kit.types import SQLEnum as KitSQLEnum


class Category(PersistedOEnum):
    """A persisted category with an alias."""

    FRUIT = define(1, aliases="produce")
    VEGETABLE = 2


class Other(PersistedOEnum):
    """A second persisted enum sharing an ordinal."""

    FRUIT = 1


class Ordinary(OEnum):
    """A non-persisted enum."""

    FRUIT = 1


class StdEnum(IntEnum):
    """A standard integer enum."""

    FRUIT = 1


class Base(DeclarativeBase):
    """Declarative base configured with enum mappings."""

    type_annotation_map = SQLEnum.map(Category, Other)


class Item(Base):
    """A row containing persisted enum values."""

    __tablename__ = "item"

    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[Category]
    optional_category: Mapped[Category | None]
    other: Mapped[Other]


@pytest.fixture
def sql_type() -> SQLEnum[Category]:
    """Return the category SQL type."""
    return SQLEnum(Category)


@pytest.fixture
def engine() -> Iterator[Engine]:
    """Provide an in-memory database engine.

    Yields:
        The database engine.
    """
    engine = create_engine("sqlite://")
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """Provide a session with the test schema.

    Yields:
        The database session.
    """
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def stored_item(session: Session) -> None:
    """Insert rows with known stored ordinals."""
    session.execute(
        text(
            "INSERT INTO item (id, category, optional_category, other) "
            "VALUES (1, 1, 2, 1), (2, 2, NULL, 1)",
        ),
    )
    session.commit()


@pytest.fixture
def cached_connection(
    engine: Engine,
) -> Iterator[tuple[Connection, dict[object, object]]]:
    """Provide a connection with a populated statement cache.

    Yields:
        The connection and its statement cache.
    """
    cache: dict[object, object] = {}
    with engine.connect().execution_options(compiled_cache=cache) as connection:
        connection.execute(
            select(bindparam("value", Category.FRUIT, type_=SQLEnum(Category))),
        )
        yield connection, cache


def test_python_type_is_configured_enum(sql_type: SQLEnum[Category]) -> None:
    result = sql_type.python_type

    assert result is Category


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, None), (Category.FRUIT, 1), (Category.VEGETABLE, 2)],
)
def test_bind_converts_enum_values(
    sql_type: SQLEnum[Category],
    engine: Engine,
    value: object,
    expected: int | None,
) -> None:
    result = sql_type.process_bind_param(cast("Category | None", value), engine.dialect)

    assert result == expected


@pytest.mark.parametrize(
    "value",
    [1, 42, "produce", "FRUIT", True, 1.0, Other.FRUIT, StdEnum.FRUIT, Ordinary.FRUIT],
)
def test_bind_rejects_nonmembers(
    sql_type: SQLEnum[Category],
    engine: Engine,
    value: object,
) -> None:
    with pytest.raises(TypeError, match="SQLEnum requires a Category member"):
        sql_type.process_bind_param(cast("Category", value), engine.dialect)


def test_sqlalchemy_wraps_bind_error(engine: Engine) -> None:
    stmt = select(bindparam("value", 1, type_=SQLEnum(Category)))
    with engine.connect() as connection, pytest.raises(StatementError) as exc_info:
        connection.execute(stmt)

    assert isinstance(exc_info.value.orig, TypeError)


@pytest.mark.parametrize(("value", "expected"), [(None, None), (1, Category.FRUIT)])
def test_result_reconstructs_enum(
    sql_type: SQLEnum[Category],
    engine: Engine,
    value: int | None,
    expected: Category | None,
) -> None:
    result = sql_type.process_result_value(value, engine.dialect)

    assert result is expected


def test_result_rejects_invalid_ordinal(
    sql_type: SQLEnum[Category],
    engine: Engine,
) -> None:
    with pytest.raises(ValueError, match="42 is not a valid Category"):
        sql_type.process_result_value(42, engine.dialect)


@pytest.mark.parametrize("enum_class", [Ordinary, StdEnum, int, None])
def test_rejects_other_types(enum_class: object) -> None:
    with pytest.raises(TypeError, match="PersistedOEnum subclass"):
        SQLEnum(cast("type[Category]", enum_class))


@pytest.mark.parametrize("enum_class", [Category, Other])
def test_annotation_map_configures_each_enum(
    enum_class: type[Category | Other],
) -> None:
    mapping = SQLEnum.map(Category, Other)
    sql_type = mapping[enum_class]

    assert isinstance(sql_type, SQLEnum)
    assert sql_type.python_type is enum_class
    assert sql_type.enum_class is enum_class


def test_annotation_map_without_enums_is_empty() -> None:
    mapping: dict[type[PersistedOEnum], KitSQLEnum[PersistedOEnum]] = SQLEnum.map()

    assert mapping == {}


@pytest.mark.parametrize("enum_class", [Ordinary, StdEnum, int, None])
def test_annotation_map_rejects_other_types(enum_class: object) -> None:
    with pytest.raises(TypeError, match="PersistedOEnum subclass"):
        SQLEnum.map(cast("type[Category]", enum_class))


def test_constructor_preserves_enum_class_keyword_and_property() -> None:
    sql_type = SQLEnum(enum_class=Category)

    assert sql_type.enum_class is Category
    assert sql_type.python_type is Category


def test_comparison_rejects_unrelated_enum() -> None:
    with pytest.raises(TypeError, match="cannot compare Category with Other"):
        _ = Item.category == Other.FRUIT


def test_arithmetic_is_unsupported() -> None:
    with pytest.raises(NotImplementedError, match="SQLEnum does not support add"):
        _ = Item.category + 1


@pytest.mark.parametrize(
    ("enum_class", "expected_entries"),
    [(Category, 1), (Other, 2)],
)
def test_statement_cache_distinguishes_enum_classes(
    cached_connection: tuple[Connection, dict[object, object]],
    enum_class: type[PersistedOEnum],
    expected_entries: int,
) -> None:
    connection, cache = cached_connection
    stmt = select(bindparam("value", next(iter(enum_class)), type_=SQLEnum(enum_class)))

    connection.execute(stmt)

    assert len(cache) == expected_entries


@pytest.mark.parametrize(
    ("category", "expected"),
    [(Category.FRUIT, 1), (Category.VEGETABLE, 2)],
)
def test_orm_persists_ordinal(
    session: Session,
    category: Category,
    expected: int,
) -> None:
    session.add(Item(category=category, optional_category=None, other=Other.FRUIT))

    session.flush()

    assert session.execute(text("SELECT category FROM item")).scalar_one() == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, None), (Category.FRUIT, 1)],
)
def test_orm_persists_nullable_ordinal(
    session: Session,
    value: Category | None,
    expected: int | None,
) -> None:
    session.add(
        Item(category=Category.FRUIT, optional_category=value, other=Other.FRUIT),
    )

    session.flush()

    assert (
        session.execute(text("SELECT optional_category FROM item")).scalar_one()
        == expected
    )


@pytest.mark.usefixtures("stored_item")
@pytest.mark.parametrize(
    ("item_id", "attribute", "expected"),
    [
        (1, "category", Category.FRUIT),
        (1, "optional_category", Category.VEGETABLE),
        (1, "other", Other.FRUIT),
        (2, "category", Category.VEGETABLE),
        (2, "optional_category", None),
    ],
)
def test_orm_loads_enum(
    session: Session,
    item_id: int,
    attribute: str,
    expected: PersistedOEnum | None,
) -> None:
    item = session.get(Item, item_id)

    assert item is not None
    assert getattr(item, attribute) is expected
