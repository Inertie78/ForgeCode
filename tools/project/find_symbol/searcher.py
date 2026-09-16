# tools/project/find_symbol/searcher.py

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def _read_lines(path: Path) -> list[str]:
    """Lit un fichier ligne par ligne, tolérant aux erreurs."""
    try:
        with open(
            path,
            "r",
            encoding="utf-8",
            errors="ignore",
        ) as f:
            return f.readlines()

    except OSError:
        return []


def _extract_name(
    match: re.Match[str],
    language: str,
    symbol_type: str,
) -> str | None:
    """
    Extrait le nom du symbole depuis un match regex.

    Cas particulier : en JavaScript, les variables ont un groupe
    supplémentaire (const/let/var) avant le nom.
    """
    lastindex = match.lastindex or 0

    if language == "javascript" and symbol_type == "variable":
        # Pattern JS variable : (const|let|var)\s+(name)\s*=
        # → group(1) = keyword, group(2) = nom
        if lastindex >= 2:
            return match.group(2)
        if lastindex >= 1:
            return match.group(1)
        return None

    # Cas standard : 1 seul groupe (le nom)
    if lastindex >= 1:
        return match.group(1)

    return None


def _match_in_line(
    line: str,
    patterns: dict[str, str],
    types_to_search: list[str],
    symbol_name: str,
    language: str,
) -> list[dict[str, Any]]:
    """Cherche le symbole dans une ligne pour tous les types demandés."""
    matches: list[dict[str, Any]] = []

    for symbol_type, pattern in patterns.items():
        if symbol_type not in types_to_search:
            continue

        match = re.search(pattern, line)
        if not match:
            continue

        name = _extract_name(match, language, symbol_type)
        if name != symbol_name:
            continue

        matches.append({
            "name": name,
            "symbol": name,
            "type": symbol_type,
        })

    return matches


def search_in_file(
    path: Path,
    root: Path,
    patterns: dict[str, str],
    types_to_search: list[str],
    symbol_name: str,
    language: str,
) -> list[dict[str, Any]]:
    """
    Cherche un symbole dans un fichier.

    Retourne une liste de matchs (potentiellement plusieurs si le symbole
    apparaît plusieurs fois).
    """
    lines = _read_lines(path)
    if not lines:
        return []

    try:
        relative_path = str(path.relative_to(root))
    except ValueError:
        relative_path = str(path)

    results: list[dict[str, Any]] = []

    for line_num, line in enumerate(lines, 1):
        line_matches = _match_in_line(
            line=line,
            patterns=patterns,
            types_to_search=types_to_search,
            symbol_name=symbol_name,
            language=language,
        )

        for hit in line_matches:
            results.append({
                **hit,
                "file": relative_path,
                "line": line_num,
                "language": language,
                "content": line.strip(),
            })

    return results
