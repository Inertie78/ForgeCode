# tools/project/analyze_dependencies/models.py

"""Types partagés pour les parsers de dépendances."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class DependencyEntry:
    """Entrée d'une dépendance."""

    version: str
    source: Path
    operator: str | None = None

    def to_dict(self) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "version": self.version,
            "source": str(self.source),
        }
        if self.operator:
            entry["operator"] = self.operator
        return entry


@dataclass
class ParseResult:
    """Résultat d'un parser."""

    dependencies: dict[str, dict[str, Any]] = field(default_factory=dict)
    dev_dependencies: dict[str, dict[str, Any]] = field(default_factory=dict)

    def is_empty(self) -> bool:
        return not self.dependencies and not self.dev_dependencies


__all__ = ["DependencyEntry", "ParseResult"]
