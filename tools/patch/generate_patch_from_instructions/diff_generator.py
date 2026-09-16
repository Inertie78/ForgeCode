# tools/patch/generate_patch_from_instructions/diff_generator.py

from __future__ import annotations

import difflib


def _normalize(code: str) -> str:
    return code.replace("\r\n", "\n").replace("\r", "\n")


def _finalize_header(line: str) -> str:
    """Ajoute un newline aux lignes d'en-tête si manquant."""
    if not line.endswith("\n"):
        return line + "\n"
    return line


def _finalize_body(line: str) -> list[str]:
    """
    Retourne la ligne (avec newline) et, si nécessaire,
    le marqueur '\\ No newline at end of file'.
    """
    if line.endswith("\n"):
        return [line]
    return [line, "\\ No newline at end of file\n"]


def generate_diff(path: str, old_code: str, new_code: str) -> str:
    """
    Génère un unified diff avec les en-têtes et les marqueurs
    '\\ No newline at end of file' correctement positionnés.
    """
    old_source = _normalize(old_code)
    new_source = _normalize(new_code)

    old_lines = old_source.splitlines(keepends=True)
    new_lines = new_source.splitlines(keepends=True)

    raw_diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile=path,
        tofile=path,
        n=3,
        lineterm="\n",
    )

    result: list[str] = []

    for line in raw_diff:
        if line.startswith(("--- ", "+++ ", "@@ ")):
            result.append(_finalize_header(line))
            continue

        result.extend(_finalize_body(line))

    patch = "".join(result)

    if patch and not patch.endswith("\n"):
        patch += "\n"

    return patch
