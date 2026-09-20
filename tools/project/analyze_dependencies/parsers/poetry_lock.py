# tools/project/analyze_dependencies/parsers/poetry_lock.py

"""Parser pour poetry.lock."""

from __future__ import annotations

from pathlib import Path

from ..base import DependencyParser
from ..helpers import load_toml
from ..models import DependencyEntry, ParseResult


class PoetryLockParser(DependencyParser):
    filenames = ("poetry.lock",)

    async def parse(self, path: Path) -> ParseResult:
        data = load_toml(path)
        result = ParseResult()

        for pkg in data.get("package", []):
            name = pkg.get("name", "")
            version = pkg.get("version", "")
            if name and version:
                result.dependencies[name] = DependencyEntry(
                    version=version,
                    source=path,
                ).to_dict()

        return result


__all__ = ["PoetryLockParser"]
