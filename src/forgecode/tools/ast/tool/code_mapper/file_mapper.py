# tools/ast/tool/code_mapper/file_mapper.py

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


_FUNCTION_PATTERN = re.compile(r'def\s+(\w+)\s*\(')
_CLASS_PATTERN = re.compile(r'class\s+(\w+)')


def _extract_function(line: str, line_num: int) -> dict[str, Any] | None:
    match = _FUNCTION_PATTERN.match(line)
    if match is None:
        return None
    return {
        "name": match.group(1),
        "line": line_num,
        "type": "function",
    }


def _extract_class(line: str, line_num: int) -> dict[str, Any] | None:
    match = _CLASS_PATTERN.match(line)
    if match is None:
        return None
    return {
        "name": match.group(1),
        "line": line_num,
        "type": "class",
    }


def _extract_import(line: str, line_num: int) -> dict[str, Any]:
    return {
        "line": line_num,
        "content": line,
    }


def map_single_file(content: str, file_path: Path) -> dict[str, Any]:
    """
    Mappe la structure d'un seul fichier :
    fonctions, classes, imports.
    """
    lines = content.splitlines()
    structure: dict[str, Any] = {
        "file": file_path.name,
        "functions": [],
        "classes": [],
        "imports": [],
        "total_lines": len(lines),
    }

    for i, line in enumerate(lines, 1):
        stripped = line.strip()

        if stripped.startswith("def "):
            func = _extract_function(stripped, i)
            if func:
                structure["functions"].append(func)
        elif stripped.startswith("class "):
            cls = _extract_class(stripped, i)
            if cls:
                structure["classes"].append(cls)
        elif stripped.startswith(("import ", "from ")):
            structure["imports"].append(_extract_import(stripped, i))

    return structure
