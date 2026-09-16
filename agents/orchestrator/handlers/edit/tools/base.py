# agents/orchestrator/handlers/edit/tools/base.py

"""
Classe de base pour les handlers EDIT.

Chaque outil EDIT implémente cette interface pour fournir :
    - une validation des arguments
    - une exécution
    - un formatage du résultat
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any

from ..constants import META_TIMELINE_KEY


# ---------------------------------------------------------------------------
# RESULT TYPES
# ---------------------------------------------------------------------------

class ValidationError:
    """Erreur de validation des arguments."""

    def __init__(
        self,
        message: str,
        error_type: str = "missing_argument",
    ) -> None:
        self.message = message
        self.error_type = error_type


# ---------------------------------------------------------------------------
# BASE HANDLER
# ---------------------------------------------------------------------------

class BaseEditTool(ABC):
    """
    Interface pour les handlers d'outils EDIT.

    Chaque outil spécialisé hérite de cette classe et implémente :
        - tool_name : nom du tool
        - validate : validation des args
        - run : exécution

    Le formatage du résultat est fourni par défaut.
    """

    # ------------------------------------------------------------------
    # CONTRACT
    # ------------------------------------------------------------------

    @property
    @abstractmethod
    def tool_name(self) -> str:
        """Nom du tool (doit correspondre à step["tool"])."""

    @abstractmethod
    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        """
        Valide les arguments du step.

        Returns:
            None si valide, sinon ValidationError
        """

    @abstractmethod
    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        """Extrait les arguments pour le tool."""

    @abstractmethod
    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        """Retourne le message de timeline."""

    # ------------------------------------------------------------------
    # EXECUTION
    # ------------------------------------------------------------------

   # tools/base.py (correction)

    async def run(
        self,
        orch: Any,
        step: dict[str, Any],
        meta: dict[str, Any],
    ) -> str:
        # 1. Validation
        error = self.validate(step)

        if error is not None:
            return self.build_error(
                error.message,
                error.error_type,
            )

        # 2. Récupération du tool
        tools = getattr(orch, "tools", None)

        if tools is None:
            return self.build_error(
                "Orchestrator tools unavailable",
                "tools_unavailable",
            )

        tool = self._get_tool(tools)

        if tool is None:
            return self.build_error(
                f"Tool '{self.tool_name}' not found",
                "tool_not_found",
            )

        # 3. Exécution
        args = self.get_tool_args(step)

        try:
            result = await tool.run(**args)
        except Exception as exc:
            return self.build_error(
                str(exc),
                "edit_execution_error",
            )

        # 4. Timeline
        message = self.get_timeline_message(step)
        meta.setdefault(META_TIMELINE_KEY, []).append(message)

        # 5. Formatage
        return self.format_result(result, step)

    # ------------------------------------------------------------------
    # HELPERS
    # ------------------------------------------------------------------

    def _get_tool(self, tools: Any) -> Any | None:
        """Récupère le tool depuis le registre."""
        try:
            return tools.get(self.tool_name)
        except (AttributeError, KeyError):
            return None

    @staticmethod
    def _record_timeline(
        meta: dict[str, Any],
        step: dict[str, Any],
    ) -> None:
        """Ajoute un message à la timeline."""
        # Implémenté par les sous-classes via get_timeline_message
        # On ne peut pas appeler self.get_timeline_message ici car c'est
        # une méthode d'instance et on est dans une staticmethod

    # ------------------------------------------------------------------
    # FORMATTING
    # ------------------------------------------------------------------

    def format_result(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """
        Formate le résultat du tool.

        Format par défaut : success/error + message.
        Les sous-classes peuvent override.
        """
        if hasattr(result, "success"):
            if result.success:
                return self.build_success(result, step)
            return self.build_failure(result, step)

        return self.build_legacy(result, step)

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Message de succès par défaut."""
        return json.dumps(
            {
                "success": True,
                "message": "Operation successful",
                "result": result.output if hasattr(result, "output") else result,
            },
            ensure_ascii=False,
        )

    def build_failure(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Message d'échec par défaut."""
        return json.dumps(
            {
                "success": False,
                "error": getattr(result, "error", "Unknown error"),
            },
            ensure_ascii=False,
        )

    def build_legacy(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Format legacy (résultat sans 'success')."""
        return json.dumps(
            {
                "success": True,
                "result": result,
            },
            ensure_ascii=False,
        )

    def build_error(
        self,
        message: str,
        error_type: str = "error",
    ) -> str:
        """Construit un JSON d'erreur."""
        return json.dumps(
            {
                "error": message,
                "error_type": error_type,
            },
            ensure_ascii=False,
        )
