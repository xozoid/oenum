"""Opinionated enums with metadata and normalized aliases."""

from __future__ import annotations

from enum import auto as auto

from oenum._enum import OEnum, PersistedOEnum, define
from oenum._version import __version__

__all__ = ["OEnum", "PersistedOEnum", "__version__", "auto", "define"]
