# agents/orchestrator/handlers/edit/tools/base.py

"""Classe de base pour les handlers EDIT.

Chaque outil EDIT implémente cette interface pour fournir :
    - une validation des arguments,
    - une exécution,
    - un formatage du résultat.

Accumulation (P0) :
    ``BaseEditTool.run`` est le point d'exécution unique de tous les
    tools d'édition. C'est donc ici que le cycle de vie de
    ``meta["last_read_content"]`` est géré :

    - après un ``read_file`` réussi, le contenu lu est stocké par
      ``path`` dans ``meta["last_read_content"]`` ;
    - après un ``edit_file`` ou ``write_file`` réussi, l'entrée est
      purgée (contenu périmé) ;
    - avant un ``edit_file`` sur un ``path``, la présence de l'entrée
      est exigée : un ``edit_file`` sans ``read_file`` préalable est
      rejeté avec un message actionnable.

Le garde-fou vit ici, pas dans le tool : le tool reste un pur
exécutant filesystem, le handler garantit le contrat système.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any

from forgecode.agents.orchestrator.meta_keys import (
    META_LAST_READ_CONTENT,
    META_TIMELINE,
)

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
# META KEYS (accumulation)
# ---------------------------------------------------------------------------

_META_LAST_READ_KEY: str = META_LAST_READ_CONTENT

# Tools whose successful execution invalidates the cached read.
_TOOLS_INVALIDATING_READ: frozenset[str] = frozenset({
    "edit_file",
    "write_file",
})

# Tools that require a prior successful read on the same path.
_TOOLS_REQUIRING_PRIOR_READ: frozenset[str] = frozenset({
    "edit_file",
})


# ---------------------------------------------------------------------------
# BASE HANDLER
# ---------------------------------------------------------------------------

class BaseEditTool(ABC):
    """Interface pour les handlers d'outils EDIT.

    Chaque outil spécialisé hérite de cette classe et implémente
    ``tool_name``, ``validate``, ``get_tool_args``, ``get_timeline_message``.

    Le cycle de vie de ``last_read_content`` et le garde-fou « edit
    exige read » sont implémentés **ici**, dans ``run``, pour être
    partagés par tous les tools sans duplication.
    """

    # ------------------------------------------------------------------
    # CONTRACT
    # ------------------------------------------------------------------

    @property
    @abstractmethod
    def tool_name(self) -> str:
        """Nom du tool (doit correspondre à ``step["tool"]``)."""

    @abstractmethod
    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        """Valide les arguments du step.

        Returns:
            ``None`` si valide, sinon ``ValidationError``.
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

    async def run(
        self,
        orch: Any,
        step: dict[str, Any],
        meta: dict[str, Any],
    ) -> str:
        """Valide, exécute le tool, gère ``last_read_content``, formate.

        Args:
            orch: Orchestrateur (porte ``tools``).
            step: Le step du plan.
            meta: Le meta du plan (mutable, partagé entre les steps).

        Returns:
            Une chaîne JSON formatée par ``format_result`` (ou par
            ``build_error`` en cas d'échec de validation / exécution).
        """
        # 1. Validation des arguments
        error = self.validate(step)
        if error is not None:
            return self.build_error(error.message, error.error_type)

        # 2. Garde-fou : edit_file exige un read_file préalable
        guard = self._check_prior_read(step, meta)
        if guard is not None:
            return guard

        # 3. Récupération du tool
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

        # 4. Exécution
        args = self.get_tool_args(step)

        try:
            result = await tool.run(**args)
        except Exception as exc:  # noqa: BLE001 — tool boundary
            return self.build_error(
                str(exc),
                "edit_execution_error",
            )

        # 5. Cycle de vie de last_read_content (AVANT formatage,
        #    pour ne dépendre que de ToolResult, pas de la string).
        self._update_last_read(step, result, meta)

        # 6. Timeline
        message = self.get_timeline_message(step)
        meta.setdefault(META_TIMELINE, []).append(message)

        # 7. Formatage
        return self.format_result(result, step)

    # ------------------------------------------------------------------
    # ACCUMULATION — last_read_content lifecycle
    # ------------------------------------------------------------------

    def _check_prior_read(
        self,
        step: dict[str, Any],
        meta: dict[str, Any],
    ) -> str | None:
        """Rejette ``edit_file`` si aucun ``read_file`` n'a peuplé le path.

        Returns:
            ``None`` si OK, ou la string d'erreur formatée.
        """
        if self.tool_name not in _TOOLS_REQUIRING_PRIOR_READ:
            return None

        path = step.get("path", "")
        if not isinstance(path, str) or not path:
            # validate() a déjà dû rejeter ; on laisse passer.
            return None

        cache = meta.get(_META_LAST_READ_KEY) or {}
        if path in cache:
            return None

        return self.build_error(
            (
                f"{self.tool_name} requires a prior read_file on "
                f"'{path}'. Re-read the file before editing it so "
                f"old_string matches the current content."
            ),
            "missing_prior_read",
        )

    def _update_last_read(
        self,
        step: dict[str, Any],
        result: Any,
        meta: dict[str, Any],
    ) -> None:
        """Peuple ou purge ``meta["last_read_content"]`` selon le tool.

        - ``read_file`` réussi → stocke ``result.output`` par ``path``.
        - ``edit_file``/``write_file`` réussi → purge l'entrée du path.
        - Échec → aucune modification.
        """
        if not getattr(result, "success", False):
            return

        path = step.get("path", "")
        if not isinstance(path, str) or not path:
            return

        cache = meta.setdefault(_META_LAST_READ_KEY, {})

        if self.tool_name == "read_file":
            cache[path] = getattr(result, "output", "") or ""
            return

        if self.tool_name in _TOOLS_INVALIDATING_READ:
            cache.pop(path, None)

    # ------------------------------------------------------------------
    # HELPERS
    # ------------------------------------------------------------------

    def _get_tool(self, tools: Any) -> Any | None:
        """Récupère le tool depuis le registre."""
        try:
            return tools.get(self.tool_name)
        except (AttributeError, KeyError):
            return None

    # ------------------------------------------------------------------
    # FORMATTING
    # ------------------------------------------------------------------

    def format_result(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Formate le résultat du tool.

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
                "result": (
                    result.output if hasattr(result, "output") else result
                ),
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
        """Format legacy (résultat sans ``success``)."""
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
        """Construit un JSON d'erreur.

        Inclut ``"success": False`` — cohérent avec ``build_failure``
        et avec les consommateurs qui testent ``data.get("success")``.
        """
        return json.dumps(
            {
                "success": False,
                "error": message,
                "error_type": error_type,
            },
            ensure_ascii=False,
        )
