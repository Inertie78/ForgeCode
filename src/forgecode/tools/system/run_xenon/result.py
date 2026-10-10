# tools/system/run_xenon/result.py

"""Construction du ToolResult final du tool run_xenon.

Utilise `radon cc --json` en back-end.

Format radon cc --json :
    {
        "path/to/file.py": [
            {
                "type": "function" | "method" | "class",
                "rank": "A".."F",
                "complexity": int,
                "name": "...",
                "lineno": int,
                "col_offset": int,
                "endline": int,
                "closures": [...]
            },
            ...
        ],
        ...
    }
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.tools.base_tool import ToolResult


# Ordre des rangs pour comparaison
RANK_ORDER: dict[str, int] = {
    "A": 0,
    "B": 1,
    "C": 2,
    "D": 3,
    "E": 4,
    "F": 5,
}


def error_result(
    message: str,
    metadata: dict[str, Any] | None = None,
) -> ToolResult:
    """Construit un ToolResult d'erreur uniforme."""
    return ToolResult(
        success=False,
        output=None,
        error=message,
        metadata=metadata or {},
    )


def parse_radon_output(stdout: str) -> dict[str, list[dict[str, Any]]]:
    """
    Parse la sortie JSON de `radon cc --json`.

    Retourne un dict vide si stdout est vide, malformé, ou non-dict.
    """
    if not stdout or not stdout.strip():
        return {}
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}

    cleaned: dict[str, list[dict[str, Any]]] = {}
    for path, blocks in data.items():
        if not isinstance(path, str) or not isinstance(blocks, list):
            continue
        cleaned[path] = [b for b in blocks if isinstance(b, dict)]
    return cleaned


def flatten_blocks(
    data: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    """
    Aplatit la structure {path: [blocks]} en une liste plate
    avec le champ `path` injecté dans chaque bloc.
    """
    flat: list[dict[str, Any]] = []
    for path, blocks in data.items():
        for block in blocks:
            entry = dict(block)
            entry["path"] = path
            flat.append(entry)
    return flat


def compute_max_rank(blocks: list[dict[str, Any]]) -> str:
    """
    Retourne le rang le plus élevé détecté.

    'A' si aucun bloc.
    """
    max_rank = "A"
    for block in blocks:
        rank = str(block.get("rank", "A")).upper()
        if rank not in RANK_ORDER:
            continue
        if RANK_ORDER[rank] > RANK_ORDER[max_rank]:
            max_rank = rank
    return max_rank


def find_blocks_above(
    blocks: list[dict[str, Any]],
    threshold: str,
) -> list[dict[str, Any]]:
    """
    Retourne les blocs strictement au-dessus du seuil.

    Un bloc de rang B n'est PAS au-dessus du seuil B.
    """
    if threshold not in RANK_ORDER:
        threshold = "B"
    limit = RANK_ORDER[threshold]

    above: list[dict[str, Any]] = []
    for block in blocks:
        rank = str(block.get("rank", "A")).upper()
        if rank not in RANK_ORDER:
            continue
        if RANK_ORDER[rank] > limit:
            above.append(
                {
                    "path": block.get("path", "?"),
                    "name": block.get("name", "?"),
                    "rank": rank,
                    "complexity": block.get("complexity"),
                    "lineno": block.get("lineno"),
                    "type": block.get("type"),
                }
            )
    return above


def build_result(
    returncode: int,
    stdout: str,
    stderr: str,
    truncated: bool,
    timeout: int,
    cwd: Any,
    path: str,
    max_absolute: str,
    max_modules: str,
) -> ToolResult:
    """
    Construit le ToolResult final du tool run_xenon.

    Règles :
        - success=True si aucun bloc > max_absolute
        - error liste les blocs fautifs (path:name rank/complexity)
    """
    data = parse_radon_output(stdout)
    blocks = flatten_blocks(data)
    max_rank = compute_max_rank(blocks)
    blocks_above = find_blocks_above(blocks, max_absolute)

    success = len(blocks_above) == 0

    error: str | None = None
    if not success:
        error = _format_error(blocks_above, max_absolute)

    # Détection d'absence de données (radon a tourné mais n'a rien trouvé)
    # → on considère ça comme un succès (pas de complexité à signaler),
    #   mais on l'expose dans metadata pour transparence.
    empty = len(blocks) == 0

    return ToolResult(
        success=success,
        output={
            "max_rank": max_rank,
            "blocks_above_b": blocks_above,
            "all_blocks": blocks,
            "files_analyzed": sorted(data.keys()),
        },
        error=error,
        metadata={
            "returncode": returncode,
            "timeout": timeout,
            "truncated": truncated,
            "cwd": str(cwd),
            "path": path,
            "max_absolute": max_absolute,
            "max_modules": max_modules,
            "empty": empty,
            "raw_stderr": stderr if not empty else "",
        },
    )


def _format_error(
    blocks_above: list[dict[str, Any]],
    threshold: str,
) -> str:
    """Construit un message d'erreur lisible."""
    header = (
        f"{len(blocks_above)} bloc(s) avec complexité "
        f"> {threshold}"
    )
    # Limiter à 5 blocs dans le message pour rester lisible
    preview = blocks_above[:5]
    lines = [
        f"  - {b['path']}:{b['lineno']} {b['name']} "
        f"[{b['rank']}, cc={b['complexity']}]"
        for b in preview
    ]
    if len(blocks_above) > 5:
        lines.append(f"  ... et {len(blocks_above) - 5} autre(s)")
    return header + "\n" + "\n".join(lines)


__all__ = [
    "error_result",
    "parse_radon_output",
    "flatten_blocks",
    "compute_max_rank",
    "find_blocks_above",
    "build_result",
    "RANK_ORDER",
]
