# tools/project/analyze_dependencies/parsers/yarn_lock.py

"""Parser pour yarn.lock."""

from __future__ import annotations

import re
from pathlib import Path

from ..base import DependencyParser
from ..models import DependencyEntry, ParseResult


class YarnLockParser(DependencyParser):
    filenames = ("yarn.lock",)

    _PATTERN = re.compile(
        r'^([^@\n]+)@[^:]+:\s*\n\s+version "([^"]+)"',
        re.MULTILINE,
    )

    async def parse(self, path: Path) -> ParseResult:
        content = path.read_text(encoding="utf-8")
        result = ParseResult()

        for match in self._PATTERN.finditer(content):
            name, version = match.groups()
            result.dependencies[name] = DependencyEntry(
                version=version,
                source=path,
            ).to_dict()

        return result


__all__ = ["YarnLockParser"]
