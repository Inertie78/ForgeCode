# models/backends/ollama/response_parser/special_tokens.py

from __future__ import annotations

from typing import Any

from .constants import SPECIAL_TOKENS


def clean_special_tokens(value: Any) -> str:
    """
    Nettoie le texte produit par Ollama.

    Supprime notamment les tokens spéciaux de template
    qui ne doivent jamais se retrouver dans une réponse
    utilisateur ou dans un patch.
    """
    if not isinstance(value, str):
        return ""

    text = value

    for token in SPECIAL_TOKENS:
        text = text.replace(token, "")

    return text
