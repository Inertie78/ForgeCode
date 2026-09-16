# agents/orchestrator/patch_pipeline/generator/sanitizer.py

from __future__ import annotations

from ..constants import CODE_FENCE, LANGUAGE_TAGS


def _strip_first_language_line(patch: str) -> str:
    """Retire la première ligne si c'est un tag de langage (python, diff...)."""
    lines = patch.splitlines(keepends=True)
    if not lines:
        return patch

    first = lines[0].strip()

    if first in LANGUAGE_TAGS:
        return "".join(lines[1:])

    return patch


def _strip_fences(patch: str) -> str:
    """
    Retire les fences markdown ``` en ne gardant que le contenu
    entre la première et la dernière fence.

    Si aucune fence n'est trouvée, retourne le patch inchangé.
    """
    lines = patch.splitlines(keepends=True)
    has_fence = any(line.strip().startswith(CODE_FENCE) for line in lines)

    if not has_fence:
        return patch

    inside = False
    kept: list[str] = []

    for line in lines:
        if line.strip().startswith(CODE_FENCE):
            inside = not inside
            continue
        # On garde les lignes À L'INTÉRIEUR des fences
        if inside:
            kept.append(line)

    return "".join(kept)


def sanitize_patch(patch: str | None) -> str:
    """
    Nettoie un patch brut issu du LLM :
    - retourne "" si None ou vide
    - retire la ligne de langage (python, diff, patch, text)
    - retire les fences markdown ```...```
    - supprime les newlines en tête
    """
    if not patch or not isinstance(patch, str):
        return ""

    patch = _strip_first_language_line(patch)
    patch = _strip_fences(patch)
    return patch.lstrip("\n")
