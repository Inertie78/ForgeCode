# tools/project/analyze_dependencies/parsers/requirements.py

"""Parser pour requirements.txt."""

from __future__ import annotations

from pathlib import Path

from ..base import DependencyParser
from ..helpers import parse_version_string
from ..models import ParseResult


class RequirementsParser(DependencyParser):
    filenames = ("requirements.txt",)

    async def parse(self, path: Path) -> ParseResult:
        result = ParseResult()

        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue

            parsed = parse_version_string(line)
            if parsed is None:
                continue

            name, entry = parsed
            entry.source = path
            result.dependencies[name] = entry.to_dict()

        return result


__all__ = ["RequirementsParser"]
