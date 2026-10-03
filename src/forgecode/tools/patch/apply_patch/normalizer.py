# tools/patch/apply_patch/normalizer.py

from __future__ import annotations


def normalize_patch(patch: str) -> str:
    """
    Normalise un patch unifié.

    - Convertit les fins de ligne Windows (\\r\\n) et Mac (\\r) en \\n
    - Ajoute un \\n final si absent
    """
    patch = patch.replace("\r\n", "\n").replace("\r", "\n")

    if not patch.endswith("\n"):
        patch += "\n"

    return patch
