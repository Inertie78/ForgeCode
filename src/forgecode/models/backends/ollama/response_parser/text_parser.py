# models/backends/ollama/response_parser/text_parser.py

from __future__ import annotations

from typing import Any

from ..text_extractor import extract_text_from_response
from .special_tokens import clean_special_tokens


def parse_text(res: Any) -> str:
    """
    Extrait le contenu texte des principaux formats Ollama.

    Délègue à `text_extractor.extract_text_from_response` qui gère :
        - objet ChatResponse (pydantic)
        - dict {"message": {"content": ...}}
        - dict {"content": ...}
        - dict {"response": ...}
        - liste de chunks
        - objets avec .dict()

    Puis applique le nettoyage des special tokens.
    """
    raw = extract_text_from_response(res)
    if not raw:
        return ""
    return clean_special_tokens(raw)
