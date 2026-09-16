# tools/ast/tool/extractors/symbol_finder.py

from __future__ import annotations

import re
from typing import Any


def _build_symbol_patterns(symbol: str) -> list[str]:
    """Construit les patterns regex pour chercher un symbole."""
    escaped = re.escape(symbol)
    return [
        rf'def\s+{escaped}\s*\(',
        rf'class\s+{escaped}\s*[:\(]',
        rf'(?m)^\s*{escaped}\s*=',
        rf'(?m)^\s*self\.{escaped}\s*=',
        rf'(?m)^\s*{escaped}\s*\(',
    ]


def _match_line(line: str, patterns: list[str]) -> bool:
    """Vérifie si une ligne matche au moins un pattern."""
    return any(re.search(p, line) for p in patterns)


def find_symbol(
    content: str,
    target: dict[str, Any],
) -> dict[str, Any]:
    """
    Trouve un symbole (fonction, classe, variable) dans le fichier.

    Retourne un dict au format des opérations AST.
    """
    symbol = target.get("symbol", "")
    if not symbol:
        return {
            "success": False,
            "output": None,
            "error": "Missing 'symbol' in target",
            "modified": False,
        }

    lines = content.splitlines()
    patterns = _build_symbol_patterns(symbol)
    file_name = target.get("path", "file")

    for i, line in enumerate(lines, 1):
        if _match_line(line, patterns):
            return {
                "success": True,
                "output": {
                    "symbol": symbol,
                    "file": file_name,
                    "line": i,
                    "content": line.strip(),
                    "found": True,
                },
                "formatted": (
                    f"Symbol '{symbol}' found at line {i}: {line.strip()}"
                ),
                "modified": False,
            }

    return {
        "success": True,
        "output": {
            "symbol": symbol,
            "file": file_name,
            "line": None,
            "content": None,
            "found": False,
        },
        "formatted": f"Symbol '{symbol}' not found in file",
        "modified": False,
    }
