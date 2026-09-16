# models/backends/ollama/text_extractor.py

from __future__ import annotations

from typing import Any, Optional

from .text_cleaner import clean_text


# ---------------------------------------------------------
# Helpers internes
# ---------------------------------------------------------

def _normalize_candidate(value: Any) -> Optional[str]:
    """
    Normalise un candidat texte : strip, vérifie que c'est bien
    une string non-vide, et applique clean_text.
    Retourne None si le candidat est inutilisable.
    """
    if not value or not isinstance(value, str):
        return None
    stripped = value.strip()
    if not stripped:
        return None
    return clean_text(stripped)


def _content_from_message(message: Any) -> Optional[str]:
    """
    Extrait `content` depuis un objet message (ChatResponse.message
    ou dict {"content": ...}).
    """
    if message is None:
        return None

    # Objet avec attribut .content
    if hasattr(message, "content"):
        return _normalize_candidate(getattr(message, "content"))

    # Dict
    if isinstance(message, dict):
        return _normalize_candidate(message.get("content"))

    return None


# ---------------------------------------------------------
# Stratégies d'extraction (chacune retourne str | None)
# ---------------------------------------------------------

def _try_chat_response_object(res: Any) -> Optional[str]:
    """res est un objet ChatResponse avec .message.content."""
    if not hasattr(res, "message"):
        return None
    return _content_from_message(getattr(res, "message"))


def _try_dict_method(res: Any) -> Optional[str]:
    """res expose une méthode .dict() (pydantic v1)."""
    if not hasattr(res, "dict"):
        return None
    try:
        res_dict = res.dict()
    except Exception:
        return None
    if not isinstance(res_dict, dict):
        return None
    return _content_from_message(res_dict.get("message"))


def _try_dict_with_message(res: Any) -> Optional[str]:
    """res est un dict {"message": {"content": ...}}."""
    if not isinstance(res, dict):
        return None
    return _content_from_message(res.get("message"))


def _try_dict_with_content(res: Any) -> Optional[str]:
    """res est un dict {"content": ...}."""
    if not isinstance(res, dict):
        return None
    if "content" not in res:
        return None
    return _normalize_candidate(res.get("content"))


def _try_dict_with_response(res: Any) -> Optional[str]:
    """res est un dict {"response": ...}."""
    if not isinstance(res, dict):
        return None
    if "response" not in res:
        return None
    return _normalize_candidate(res.get("response"))


def _try_list_of_chunks(res: Any) -> Optional[str]:
    """res est une liste de chunks {"message": {"content": ...}}."""
    if not isinstance(res, list):
        return None

    parts: list[str] = []
    for chunk in res:
        if not isinstance(chunk, dict):
            continue
        msg = chunk.get("message")
        if not isinstance(msg, dict):
            continue
        content = msg.get("content")
        if isinstance(content, str) and content:
            parts.append(content)

    if not parts:
        return None

    joined = "".join(parts).strip()
    if not joined:
        return None
    return clean_text(joined)


def _try_dunder_dict(res: Any) -> Optional[str]:
    """res expose .__dict__ avec un message objet."""
    if not hasattr(res, "__dict__"):
        return None
    try:
        res_dict = res.__dict__
    except Exception:
        return None
    if not isinstance(res_dict, dict):
        return None
    return _content_from_message(res_dict.get("message"))


# ---------------------------------------------------------
# API publique
# ---------------------------------------------------------

def _try_openai_choices(res: Any) -> Optional[str]:
    """
    res est un dict {"choices": [{"message": {"content": ...}}]}.

    Format OpenAI-compatible : certains proxys (LM Studio, vLLM,
    OpenRouter) renvoient ce format au lieu du format Ollama natif.
    """
    if not isinstance(res, dict):
        return None

    choices = res.get("choices")
    if not isinstance(choices, list) or not choices:
        return None

    choice = choices[0]
    if not isinstance(choice, dict):
        return None

    message = choice.get("message")
    return _content_from_message(message)

_STRATEGIES = (
    _try_chat_response_object,
    _try_openai_choices, 
    _try_dict_method,
    _try_dict_with_message,
    _try_dict_with_content,
    _try_dict_with_response,
    _try_list_of_chunks,
    _try_dunder_dict,
)


def extract_text_from_response(res: Any) -> str:
    """
    Extrait le texte d'une réponse Ollama de manière robuste.
    Essaie chaque stratégie dans l'ordre et retourne le premier
    résultat non-vide.
    """
    if res is None:
        return ""

    for strategy in _STRATEGIES:
        try:
            result = strategy(res)
        except Exception:
            continue
        if result:
            return result

    return ""
