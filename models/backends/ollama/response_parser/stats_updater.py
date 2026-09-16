# models/backends/ollama/response_parser/stats_updater.py

from __future__ import annotations

from typing import Any

from .constants import (
    COMPLETION_TOKEN_KEYS,
    CONTEXT_WINDOW_KEYS,
    PROMPT_TOKEN_KEYS,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _safe_int(value: Any, default: int = 0) -> int:
    """Convertit en int, retourne default si échec ou None."""
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _first_present(
    source: dict[str, Any],
    keys: tuple[str, ...],
    default: Any = None,
) -> Any:
    """Retourne la première valeur non-None parmi plusieurs clés."""
    for key in keys:
        value = source.get(key)
        if value is not None:
            return value
    return default


# ---------------------------------------------------------------------------
# EXTRACTION PAR CHAMP
# ---------------------------------------------------------------------------


def _extract_prompt_tokens(res: dict[str, Any]) -> int:
    """Extrait prompt_tokens depuis différents formats."""
    value = _first_present(res, PROMPT_TOKEN_KEYS, 0)
    return _safe_int(value)


def _extract_completion_tokens(res: dict[str, Any]) -> int:
    """Extrait completion_tokens depuis différents formats."""
    value = _first_present(res, COMPLETION_TOKEN_KEYS, 0)
    return _safe_int(value)


def _extract_context_window(
    res: dict[str, Any],
    default_context: Any,
) -> int:
    """Extrait context_window depuis différents formats."""
    value = _first_present(
        res,
        CONTEXT_WINDOW_KEYS,
        default_context,
    )
    return _safe_int(value)


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


def update_stats(
    stats: Any,
    res: Any,
    default_context: Any,
) -> None:
    """
    Met à jour les statistiques de génération Ollama.

    Supporte :
        - prompt_eval_count / prompt_tokens
        - eval_count / completion_tokens
        - context_window / context_length / num_ctx
    """
    if not isinstance(stats, dict):
        return

    if not isinstance(res, dict):
        res = {}

    prompt_tokens = _extract_prompt_tokens(res)
    completion_tokens = _extract_completion_tokens(res)
    context_window = _extract_context_window(res, default_context)

    stats["prompt_tokens"] = prompt_tokens
    stats["completion_tokens"] = completion_tokens
    stats["total_tokens"] = prompt_tokens + completion_tokens
    stats["context_window"] = context_window
