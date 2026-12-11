# models/backends/ollama/payload_builder.py

from __future__ import annotations

from typing import Any


# ============================================================================
# CONSTANTES
# ============================================================================

DEFAULT_ROLE = "user"
DEFAULT_CONTENT = ""


class OllamaPayloadBuilder:
    """
    Construit les payloads destinés au client Ollama.

    Deux types de payload :
        - chat       : build_chat_payload()
        - embeddings : build_embedding_payload()
    """

    SPECIAL_STOP_TOKENS = [
        "<|im_end|>",
        "<|eot_id|>",
        "<|endoftext|>",
    ]

    # ------------------------------------------------------------------
    # MESSAGES
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_messages(
        raw_messages: Any,
    ) -> list[dict[str, Any]]:
        """Normalise une liste de messages en dict role/content."""
        messages: list[dict[str, Any]] = []

        for msg in raw_messages:
            messages.append({
                "role": msg.get("role", DEFAULT_ROLE),
                "content": msg.get("content", DEFAULT_CONTENT),
            })

        return messages

    def _build_messages(self, request: Any) -> list[dict[str, Any]]:
        """Construit la liste des messages, system prompt en premier."""
        messages = self._normalize_messages(request.messages)

        if request.system_prompt:
            messages = [
                {
                    "role": "system",
                    "content": request.system_prompt,
                },
                *messages,
            ]

        return messages

    # ------------------------------------------------------------------
    # OPTIONS
    # ------------------------------------------------------------------

    @staticmethod
    def _build_options(cfg: Any) -> dict[str, Any]:
        """Construit le dict 'options' de base.

        D34.3-07 : ``num_ctx`` est propagé s'il est défini dans la
        config (Ollama a un défaut de 8192, souvent trop petit pour
        les prompts ForgeCode à 17k+ tokens).
        """
        options: dict[str, Any] = {
            "temperature": getattr(cfg, "temperature", 0.0),
            "num_predict": getattr(cfg, "max_tokens", 2048),
            "top_p": getattr(cfg, "top_p", 0.95),
        }
        num_ctx = getattr(cfg, "num_ctx", None)
        if num_ctx is not None:
            options["num_ctx"] = int(num_ctx)
        return options

    # ------------------------------------------------------------------
    # STOP TOKENS
    # ------------------------------------------------------------------

    def _resolve_stop_tokens(self, cfg: Any) -> list[str]:
        """
        Construit la liste finale des stop tokens.

        Prend les tokens configurés (str → liste, itérable → liste)
        puis y ajoute les SPECIAL_STOP_TOKENS non déjà présents.
        """
        configured = cfg.stop

        if not configured:
            stop_tokens: list[str] = []
        elif isinstance(configured, str):
            stop_tokens = [configured]
        else:
            stop_tokens = list(configured)

        for token in self.SPECIAL_STOP_TOKENS:
            if token not in stop_tokens:
                stop_tokens.append(token)

        return stop_tokens

    # ------------------------------------------------------------------
    # JSON MODE
    # ------------------------------------------------------------------

    @staticmethod
    def _add_json_format_if_needed(
        payload: dict[str, Any],
        cfg: Any,
    ) -> None:
        """Ajoute 'format': 'json' si demandé explicitement."""
        response_format = getattr(cfg, "response_format", None)
        if response_format == "json":
            payload["format"] = "json"

    # ------------------------------------------------------------------
    # TOOLS
    # ------------------------------------------------------------------

    @staticmethod
    def _add_tool_fields(
        payload: dict[str, Any],
        request: Any,
    ) -> None:
        """Ajoute les champs tools et tool_choice si présents."""
        if request.tools:
            payload["tools"] = [
                t.model_dump() for t in request.tools
            ]

        if request.tool_choice:
            payload["tool_choice"] = request.tool_choice

    # ------------------------------------------------------------------
    # CHAT (API PUBLIQUE)
    # ------------------------------------------------------------------

    def build_chat_payload(
        self,
        request: Any,
        stream: bool = False,
    ) -> dict[str, Any]:
        """
        Construit un payload de chat complet pour Ollama.

        Supporte :
            - messages + system prompt
            - options (temperature, num_predict, top_p)
            - stop tokens (défaut + configurés)
            - JSON mode (via cfg.response_format == "json")
            - tools + tool_choice
        """
        cfg = request.config

        payload: dict[str, Any] = {
            "model": cfg.model_name,
            "messages": self._build_messages(request),
            "stream": stream,
            "options": self._build_options(cfg),
        }

        self._add_json_format_if_needed(payload, cfg)

        stop_tokens = self._resolve_stop_tokens(cfg)
        if stop_tokens:
            payload["options"]["stop"] = stop_tokens

        self._add_tool_fields(payload, request)

        return payload

    # ------------------------------------------------------------------
    # EMBEDDINGS (API PUBLIQUE)
    # ------------------------------------------------------------------

    @staticmethod
    def build_embedding_payload(
        request: Any,
        text: str,
    ) -> dict[str, Any]:
        """Construit un payload d'embedding."""
        return {
            "model": request.config.model_name,
            "prompt": text,
        }
