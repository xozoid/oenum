# œnum

[![CI][ci-badge]][ci] [![PyPI][pypi-badge]][pypi-url]

œnum (/ˈoʊ.nəm/, OH-num) is a project for opinionated Python enums with declarative
metadata, explicit aliases, and uniqueness by default.

Python 3.12 or later is required.

## Installation

```sh
pip install oenum
```

## Usage

```python
from oenum import OEnum, PersistedOEnum, auto, define


class Direction(OEnum):
    NORTH = auto()
    SOUTH = auto()
    EAST = auto()
    WEST = define(desc="Where the Elves sailed across the Great Sea to Valinor")


class Category(PersistedOEnum):
    UNKNOWN = 0
    FRUIT = define(
        1,
        desc="The ripened, seed-bearing ovary of a flowering plant",
        aliases=("produce",),
    )
    GREEN_BEAN = 2
    VEGETABLE = define(3, aliases="lettuce")
    API = define(4, heading="API settings")


assert Category("produce") is Category.FRUIT
assert Category(" green bean ") is Category.GREEN_BEAN
assert Category.FRUIT.__doc__.startswith("The ripened,")
assert Category.FRUIT.pretty == "Fruit"
assert Category.FRUIT.public == "fruit"
assert Category.GREEN_BEAN.__doc__ == "Green bean"
assert Category.GREEN_BEAN.pretty == "Green Bean"
assert Category.GREEN_BEAN.heading == "Green bean"
assert Category.GREEN_BEAN.public == "green_bean"
assert Category.API.heading == "API settings"
```

`OEnum` and `PersistedOEnum` use integer ordinals; booleans aren't allowed as ordinals.
`PersistedOEnum` members also compare as integers and require an explicit ordinal for
each member. `OEnum` supports `auto()` and omitted ordinals in `define()`. `define()`
adds an optional member description and lookup aliases. An alias can be a string or a
tuple of strings; aliases are alternate lookup values, not extra members. Members
without an explicit description have a readable description derived from their name. The
`desc` property returns that description, while `pretty` and `public` provide
title-cased and lowercase forms of the name. The `heading` property defaults to the
sentence-cased `pretty` value, preserving words that are already all caps. Pass
`heading=` to `define()` to set it explicitly; the supplied text is preserved verbatim.
Headings are independent of descriptions and can be customized separately from `pretty`.

Use `all_descriptions()` to get a dictionary of public names and descriptions, in member
declaration order. Pass `raw_keys=True` to use enum members as keys instead. Lookup
aliases aren't included as separate entries.

```python
assert Category.all_descriptions()["green_bean"] == "Green bean"
assert Category.all_descriptions(raw_keys=True)[Category.FRUIT].startswith(
    "The ripened,"
)
```

Name and alias lookup strips surrounding whitespace, converts to lowercase, and replaces
spaces with underscores. Exact value lookup takes precedence. Canonical values must be
unique, and ambiguous normalized names and aliases are rejected when the class is
created. Unknown values raise `ValueError`.

## SQLAlchemy integration

Install the optional integration with `pip install "oenum[sqlalchemy]"`, which installs
sqlalchemy-kit and SQLAlchemy. `SQLEnum` adapts sqlalchemy-kit's enum type, restricting
it to `PersistedOEnum` subclasses. It stores integer ordinals and returns enum members
when reading rows:

```python
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from oenum.sqlalchemy import SQLEnum


class Base(DeclarativeBase):
    type_annotation_map = SQLEnum.map(Category)


class Item(Base):
    __tablename__ = "item"

    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[Category]
```

Pass each persisted enum to `SQLEnum.map(Category, Status, ...)` on the declarative base
to use it in annotations without specifying `mapped_column(SQLEnum(...))` for every
field.

Nullable columns preserve `None`. Bind values must be members of the configured enum
class or `None`; raw ordinals, names, aliases, and unrelated enum members raise
`TypeError` during bind conversion. SQLAlchemy wraps exceptions raised while processing
bind parameters in `sqlalchemy.exc.StatementError`, with the original exception in its
`orig` attribute. Reading an invalid database ordinal raises `ValueError` during result
conversion. Choose ordinals carefully: changing them requires a data migration.
`SQLEnum` doesn't create database constraints or migrations. It only accepts
`PersistedOEnum` subclasses.

SQL expressions follow sqlalchemy-kit's enum operator rules: comparisons, membership,
ranges, ordering, distinctness, and null checks are supported. Arithmetic is rejected,
as are comparisons between unrelated enum classes. Parse names and aliases with the enum
class before passing members to database operations.

Applications already using sqlalchemy-kit can pass `PersistedOEnum` subclasses directly
to `sqlalchemy_kit.types.SQLEnum` and its `.map()` helper. sqlalchemy-kit's type also
accepts ordinary `IntEnum` and `StrEnum` classes; oenum's adapter keeps the explicit
persisted-ordinal requirement.

## Development setup

Install Git, Python 3.12 or later, [uv](https://docs.astral.sh/uv/), Node.js 24 or later
with npm, and Vale. From the repository root, run:

```sh
tools/env.sh
```

The script synchronizes Python dependencies, installs `prek` hooks and npm dependencies,
and prepares Vale and optional `autoenv` files. See [CONTRIBUTING.md](CONTRIBUTING.md)
for development checks and release instructions.

[ci]: https://github.com/xozoid/oenum/actions/workflows/ci.yml?query=branch%3Amain
[ci-badge]:
  https://github.com/xozoid/oenum/actions/workflows/ci.yml/badge.svg?branch=main
[pypi-badge]: https://img.shields.io/pypi/v/oenum.svg
[pypi-url]: https://pypi.org/project/oenum/
