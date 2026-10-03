# tools/project/analyze_dependencies/parsers/package_lock.py

"""Parser pour package-lock.json."""

from __future__ import annotations

from pathlib import Path

from ..base import DependencyParser
from ..helpers import load_json
from ..models import DependencyEntry, ParseResult


class PackageLockParser(DependencyParser):
    filenames = ("package-lock.json",)

    async def parse(self, path: Path) -> ParseResult:
        data = load_json(path)
        result = ParseResult()

        for name, info in data.get("packages", {}).items():
            if name == "":
                continue
            version = info.get("version", "")
            if version:
                result.dependencies[name] = DependencyEntry(
                    version=version,
                    source=path,
                ).to_dict()

        return result


__all__ = ["PackageLockParser"]
