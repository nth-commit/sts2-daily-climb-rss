"""One module per game version whose daily generation has been reverse engineered.

Each module provides:
  VERSION                 version string, e.g. "v0.107.1"
  generate_daily(date)    dict with date, seed, character, ascension, modifiers
  describe_modifier(m)    (title, description) for one modifier entry
  CHARACTER_NAMES         character ID -> display name
  ASCENSION_TITLES        ascension level -> title

To add a version, copy the newest module, change what the patch changed, and add
it to MODULES. The workflow builds a feed for every version listed here.
"""

from __future__ import annotations

from types import ModuleType

from . import v0_107_1, v0_115_0

MODULES = [v0_107_1, v0_115_0]


def _key(version: str) -> tuple:
    return tuple(int(p) for p in version.lstrip("v").split("."))


VERSIONS = {m.VERSION: m for m in sorted(MODULES, key=lambda m: _key(m.VERSION))}


def names() -> list[str]:
    """Version strings, oldest first."""
    return list(VERSIONS)


def latest() -> ModuleType:
    return VERSIONS[names()[-1]]


def get(version: str) -> ModuleType:
    v = version if version.startswith("v") else f"v{version}"
    if v not in VERSIONS:
        raise KeyError(f"unknown game version {version}; known: {', '.join(VERSIONS)}")
    return VERSIONS[v]
