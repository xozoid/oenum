# œnum

[![CI][ci-badge]][ci] [![PyPI][pypi-badge]][pypi-url]

œnum (/ˈoʊ.nəm/, OH-num) is a project for opinionated Python enums with declarative
metadata, explicit aliases, and uniqueness by default.

The enum API and optional SQLAlchemy integration are planned but not yet implemented.
The repository currently contains only the package scaffold. Python 3.12 or later is
required.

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
