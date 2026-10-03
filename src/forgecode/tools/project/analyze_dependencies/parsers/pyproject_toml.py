# tools/project/analyze_dependencies/parsers/pyproject_toml.py

"""Parser pour pyproject.toml (Poetry + PEP 621)."""

from __future__ import annotations

from pathlib import Path

from ..base import DependencyParser
from ..helpers import load_toml, parse_version_string
from ..models import DependencyEntry, ParseResult


class PyprojectTomlParser(DependencyParser):
    filenames = ("pyproject.toml",)

    async def parse(self, path: Path) -> ParseResult:
        data = load_toml(path)
        result = ParseResult()

        self._parse_poetry(data, path, result)
        self._parse_pep621(data, path, result)

        return result

    @staticmethod
    def _parse_poetry(
        data: dict,
        path: Path,
        result: ParseResult,
    ) -> None:
        poetry = data.get("tool", {}).get("poetry", {})
        for name, version in poetry.get("dependencies", {}).items():
            if name == "python":
                continue
            if not isinstance(version, str):
                version = version.get("version", "*")
            result.dependencies[name] = DependencyEntry(
                version=version,
                source=path,
            ).to_dict()

    @staticmethod
    def _parse_pep621(
        data: dict,
        path: Path,
        result: ParseResult,
    ) -> None:
        for dep in data.get("project", {}).get("dependencies", []):
            parsed = parse_version_string(dep)
            if parsed is None:
                continue

            name, entry = parsed
            entry.source = path
            result.dependencies[name] = entry.to_dict()


__all__ = ["PyprojectTomlParser"]
