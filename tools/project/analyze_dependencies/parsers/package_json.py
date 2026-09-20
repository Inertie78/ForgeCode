# tools/project/analyze_dependencies/parsers/package_json.py

"""Parser pour package.json."""

from __future__ import annotations

from pathlib import Path

from ..base import DependencyParser
from ..helpers import load_json
from ..models import DependencyEntry, ParseResult


class PackageJsonParser(DependencyParser):
    filenames = ("package.json",)

    async def parse(self, path: Path) -> ParseResult:
        data = load_json(path)
        result = ParseResult()

        for name, version in data.get("dependencies", {}).items():
            result.dependencies[name] = DependencyEntry(
                version=version,
                source=path,
            ).to_dict()

        for name, version in data.get("devDependencies", {}).items():
            result.dev_dependencies[name] = DependencyEntry(
                version=version,
                source=path,
            ).to_dict()

        return result


__all__ = ["PackageJsonParser"]
