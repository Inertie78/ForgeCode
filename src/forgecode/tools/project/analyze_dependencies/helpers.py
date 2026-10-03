# tools/project/analyze_dependencies/helpers.py

"""Fonctions utilitaires pour les parsers."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Any

from .models import DependencyEntry


# Regex commun : package == version
_VERSION_PATTERN = re.compile(r"^([a-zA-Z0-9_\-]+)([=<>~!]+)(.+)$")


def parse_version_string(
    line: str,
) -> tuple[str, DependencyEntry] | None:
    """
    Parse une ligne du format `package==version`.

    Returns:
        (name, entry) si la ligne matche, None sinon.

    Exemple:
        >>> parse_version_string("requests==2.31.0")
        ('requests', DependencyEntry(version='2.31.0', source=Path(''), operator='=='))
    """
    match = _VERSION_PATTERN.match(line.strip())
    if not match:
        return None

    name, operator, version = match.groups()

    entry = DependencyEntry(
        version=version.strip(),
        source=Path(""),
        operator=operator,
    )
    return name, entry


def load_toml(path: Path) -> dict[str, Any]:
    """Charge un fichier TOML."""
    with open(path, "rb") as f:
        return tomllib.load(f)


def load_json(path: Path) -> dict[str, Any]:
    """Charge un fichier JSON."""
    return json.loads(path.read_text(encoding="utf-8"))


__all__ = ["parse_version_string", "load_toml", "load_json"]
