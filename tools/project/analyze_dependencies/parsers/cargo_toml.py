# tools/project/analyze_dependencies/parsers/cargo_toml.py

"""Parser pour Cargo.toml (Rust)."""

from __future__ import annotations

from pathlib import Path

from ..base import DependencyParser
from ..helpers import load_toml
from ..models import DependencyEntry, ParseResult


class CargoTomlParser(DependencyParser):
    filenames = ("Cargo.toml",)

    async def parse(self, path: Path) -> ParseResult:
        data = load_toml(path)
        result = ParseResult()

        for name, version in data.get("dependencies", {}).items():
            if isinstance(version, dict):
                version = version.get("version", "*")

            result.dependencies[name] = DependencyEntry(
                version=version,
                source=path,
            ).to_dict()

        return result


__all__ = ["CargoTomlParser"]
