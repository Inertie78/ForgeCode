# models/backends/llama_cpp/response_parser.py

from __future__ import annotations

from typing import Any


class LlamaCppParser:
    """
    Extrait texte + stats depuis la réponse llama.cpp.

    Compatible avec :
        - create_chat_completion() (format OpenAI-like)
        - create_completion() (format legacy)
        - streaming (delta)
    """

    # ---------------------------------------------------------
    # TEXTE FINAL
    # ---------------------------------------------------------

    def parse_text(self, res: Any) -> str:
        """Extrait le contenu texte d'une réponse non-streaming."""
        if not res:
            return ""

        choices = self._get(res, "choices")
        if isinstance(choices, list) and choices:
            choice = choices[0]

            message = self._get(choice, "message")
            if message is not None:
                content = self._get(message, "content")
                if isinstance(content, str):
                    return content

            text = self._get(choice, "text")
            if isinstance(text, str):
                return text

            delta = self._get(choice, "delta")
            if delta is not None:
                content = self._get(delta, "content")
                if isinstance(content, str):
                    return content

        content = self._get(res, "content")
        if isinstance(content, str):
            return content

        return ""

    # ---------------------------------------------------------
    # STREAMING
    # ---------------------------------------------------------

    def parse_stream_token(self, chunk: Any) -> str:
        """Extrait un token depuis un chunk de streaming."""
        if not chunk:
            return ""

        choices = self._get(chunk, "choices")
        if isinstance(choices, list) and choices:
            choice = choices[0]

            delta = self._get(choice, "delta")
            if delta is not None:
                content = self._get(delta, "content")
                if isinstance(content, str):
                    return content

            text = self._get(choice, "text")
            if isinstance(text, str):
                return text

        content = self._get(chunk, "content")
        if isinstance(content, str):
            return content

        return ""

    # ---------------------------------------------------------
    # STATS
    # ---------------------------------------------------------

    def update_stats(
        self,
        stats: dict,
        res: Any,
        default_ctx: int,
    ) -> None:
        """
        Met à jour les stats depuis la réponse llama.cpp.

        `res` peut être :
            - un dict (format OpenAI)
            - un objet TypedDict (avec .get())
            - None ou {}
        """
        usage: dict = {}
        if res:
            usage_raw = self._get(res, "usage")
            if isinstance(usage_raw, dict):
                usage = usage_raw

        prompt_tokens = self._coerce_int(
            usage.get("prompt_tokens", 0)
        )
        completion_tokens = self._coerce_int(
            usage.get("completion_tokens", 0)
        )

        stats["prompt_tokens"] = prompt_tokens
        stats["completion_tokens"] = completion_tokens
        stats["total_tokens"] = prompt_tokens + completion_tokens
        stats["context_window"] = default_ctx

    # ---------------------------------------------------------
    # HELPERS
    # ---------------------------------------------------------

    @staticmethod
    def _get(obj: Any, key: str, default: Any = None) -> Any:
        """Accès uniforme à une clé sur un dict ou un objet TypedDict."""
        if obj is None:
            return default

        get_method = getattr(obj, "get", None)
        if callable(get_method):
            try:
                return get_method(key, default)
            except (TypeError, AttributeError):
                pass

        if isinstance(obj, dict):
            return obj.get(key, default)

        return getattr(obj, key, default)

    @staticmethod
    def _coerce_int(value: Any) -> int:
        """Convertit une valeur en int de manière sûre."""
        if value is None:
            return 0
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        if isinstance(value, str):
            try:
                return int(value)
            except ValueError:
                return 0
        return 0
