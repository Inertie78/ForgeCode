# benchmarks/agentic/sandbox/markdown.py

"""Nettoyage du markdown résiduel produit par le LLM."""

from __future__ import annotations

from .constants import _LEADING_LANG_RE, _MARKDOWN_BLOCK_RE


def strip_markdown(text: str) -> tuple[str, bool]:
    """
    Nettoie une réponse LLM pour la rendre exécutable.

    Traite :
        1. Bloc markdown englobant : ```python ... ```
        2. Mot de langage résiduel en début : "python\\n..."
        3. Espaces superflus en début/fin

    Returns:
        (texte_nettoyé, a_été_modifié)
    """
    stripped = text.strip()
    modified = False

    match = _MARKDOWN_BLOCK_RE.match(stripped)
    if match:
        stripped = match.group(1).strip()
        modified = True

    lang_match = _LEADING_LANG_RE.match(stripped)
    if lang_match:
        stripped = stripped[lang_match.end():]
        modified = True

    if modified:
        return stripped, True
    return text, False
