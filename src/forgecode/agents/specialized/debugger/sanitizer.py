# agents/specialized/debugger/sanitizer.py

from __future__ import annotations

from typing import Any

from .constants import JSON_FENCE, PLAIN_FENCE, TRANSPORT_TOKENS


def _strip_transport_tokens(text: str) -> str:
    """Retire les tokens de transport (im_end, im_start, endoftext)."""
    for token in TRANSPORT_TOKENS:
        text = text.replace(token, "")
    return text


def _strip_code_fences(text: str) -> str:
    """Retire les fences markdown ```json ... ``` ou ``` ... ```."""
    if text.startswith(JSON_FENCE) and text.endswith(PLAIN_FENCE):
        text = text[len(JSON_FENCE):-len(PLAIN_FENCE)]
        return text.strip()

    if text.startswith(PLAIN_FENCE) and text.endswith(PLAIN_FENCE):
        text = text[len(PLAIN_FENCE):-len(PLAIN_FENCE)]
        return text.strip()

    return text


def sanitize_llm_output(text: Any) -> str:
    """
    Nettoie les artefacts de transport les plus fréquents
    avant le parsing JSON.
    """
    if not isinstance(text, str):
        return ""

    cleaned = text.strip()
    cleaned = _strip_transport_tokens(cleaned)
    cleaned = cleaned.strip()
    cleaned = _strip_code_fences(cleaned)

    return cleaned
