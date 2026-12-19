# core/repo_map/renderer.py

"""Renderers pour la Repo Map.

Deux formats :

- ``render_text`` : format aider-style compact, prompt-ready pour LLM.
- ``render_json`` : format machine (debug, replay), déterministe.

Format texte (exemple) ::

    # Repo Map (ForgeCode) — 47 files, 1987/2000 tokens

    src/forgecode/core/context/context_manager.py  [0.042]
      class ContextManager
        def build_context(query: str) -> list[dict]
        def __init__(workspace_root, max_tokens=4096, ...)
      def _resolve_ranker(...)  # internal

    src/forgecode/core/indexer/analyzer.py  [0.038]
      class ProjectAnalyzer
        def analyze_file(path: str, content: str) -> FileAnalysis | None

Notes :

- Une ligne par symbole.
- Indentation 2 espaces (top-level), 4 espaces (méthode).
- ``# internal`` si le nom simple commence par ``_``.
- Signature tronquée à 80 chars avec ``...``.
"""

from __future__ import annotations

import dataclasses
import json

from forgecode.core.repo_map.budget import (
    MAX_SIGNATURE_LEN,
    RepoMap,
)


# ─────────────────────────────────────────────────────────────────────
# Rendu texte
# ─────────────────────────────────────────────────────────────────────

def _truncate(sig: str, limit: int = MAX_SIGNATURE_LEN) -> str:
    """Tronque une signature avec ``...`` si trop longue."""
    if len(sig) <= limit:
        return sig
    return sig[: limit - 3] + "..."


def _is_internal(name: str) -> bool:
    """True si le nom simple du symbole commence par ``_``."""
    return name.rsplit(".", 1)[-1].startswith("_")


def _render_header(repo_map: RepoMap) -> str:
    """Ligne d'en-tête de la Repo Map."""
    included = len(repo_map.files_included)
    return (
        f"# Repo Map ({repo_map.root}) — "
        f"{included} files, "
        f"{repo_map.tokens_used}/{repo_map.tokens_budget} tokens"
    )


def _render_symbol_lines(repo_map: RepoMap, file_path: str) -> list[str]:
    """Rend les lignes de symboles d'un fichier (indentées)."""
    lines: list[str] = []
    for sym in repo_map.symbols:
        if sym.file != file_path:
            continue
        indent = "    " if sym.kind == "method" else "  "
        sig = _truncate(sym.signature)
        suffix = "  # internal" if _is_internal(sym.name) else ""
        lines.append(f"{indent}{sig}{suffix}")
    return lines


def render_text(repo_map: RepoMap) -> str:
    """Rend la Repo Map en texte compact (prompt-ready LLM)."""
    if not repo_map.files_included:
        return _render_header(repo_map) + "\n"

    lines: list[str] = [_render_header(repo_map), ""]

    for path in repo_map.files_included:
        score = repo_map.score_of(path)
        lines.append(f"{path}  [{score:.3f}]")
        lines.extend(_render_symbol_lines(repo_map, path))
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


# ─────────────────────────────────────────────────────────────────────
# Rendu JSON
# ─────────────────────────────────────────────────────────────────────

def render_json(repo_map: RepoMap) -> str:
    """Rend la Repo Map en JSON déterministe (debug, replay)."""
    payload = dataclasses.asdict(repo_map)
    return json.dumps(payload, indent=2, sort_keys=True, default=list)


__all__ = ["render_text", "render_json"]
