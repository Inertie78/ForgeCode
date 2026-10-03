# tools/project/analyze_dependencies/parsers/__init__.py

"""Registry automatique des parsers."""

from __future__ import annotations

from .cargo_toml import CargoTomlParser
from .package_json import PackageJsonParser
from .package_lock import PackageLockParser
from .poetry_lock import PoetryLockParser
from .pyproject_toml import PyprojectTomlParser
from .requirements import RequirementsParser
from .yarn_lock import YarnLockParser

#: Liste ordonnée des parsers disponibles
PARSERS: tuple[type, ...] = (
    RequirementsParser,
    PackageJsonParser,
    CargoTomlParser,
    PyprojectTomlParser,
    PoetryLockParser,
    YarnLockParser,
    PackageLockParser,
)


__all__ = [
    "PARSERS",
    "RequirementsParser",
    "PackageJsonParser",
    "CargoTomlParser",
    "PyprojectTomlParser",
    "PoetryLockParser",
    "YarnLockParser",
    "PackageLockParser",
]
