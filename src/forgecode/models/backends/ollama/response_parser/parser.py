# models/backends/ollama/response_parser/parser.py

from __future__ import annotations

from typing import Any

from forgecode.models.core.base import ToolCall

from .special_tokens import clean_special_tokens
from .stats_updater import update_stats
from .text_parser import parse_text as _parse_text
from .tool_call_parser import parse_tool_calls as _parse_tool_calls


class OllamaResponseParser:
    """
    Parse les réponses Ollama.

    Supporte :
    - format Ollama natif
    - format OpenAI-compatible
    - réponses normales
    - réponses contenant des tokens spéciaux de template
    - tool calls
    - statistiques
    """

    # ------------------------------------------------------------------
    # NETTOYAGE
    # ------------------------------------------------------------------

    @staticmethod
    def clean_text(value: Any) -> str:
        """Nettoie les special tokens de template."""
        return clean_special_tokens(value)

    # ------------------------------------------------------------------
    # TEXTE
    # ------------------------------------------------------------------

    def parse_text(self, res: Any) -> str:
        """Extrait le contenu texte."""
        return _parse_text(res)

    # ------------------------------------------------------------------
    # TOOL CALLS
    # ------------------------------------------------------------------

    def parse_tool_calls(self, res: Any) -> list[ToolCall]:
        """Extrait les tool calls."""
        return _parse_tool_calls(res)

    # ------------------------------------------------------------------
    # STATS
    # ------------------------------------------------------------------

    def update_stats(
        self,
        stats: Any,
        res: Any,
        default_context: Any,
    ) -> None:
        """Met à jour les statistiques de génération."""
        update_stats(stats, res, default_context)
