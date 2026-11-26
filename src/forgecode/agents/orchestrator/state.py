# agents/orchestrator/state.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager


MAX_FAILURE_HISTORY = 5


class AutonomousState:
    """
    État persistant entre les itérations du mode autonome.

    Responsabilités :
        - historique des échecs (limité à MAX_FAILURE_HISTORY)
        - flag is_retry
        - compteur retry_count
        - construction du contexte de retry pour le planner
        - injection dans le ctx
    """

    def __init__(self) -> None:
        self._logger = LoggerManager.get_logger(self.__class__.__name__)
        self._failure_history: list[dict[str, Any]] = []
        self._is_retry: bool = False
        self._retry_count: int = 0

        # Bloc 31 chantier 2 (D9) — compteur de révisions
        # autonomes, distinct de retry_count (chemin ReAct classique).
        # Budget contrôlé par AutonomousPlanner._MAX_REVISIONS = 3.
        self._revision_count: int = 0

    # ------------------------------------------------------------------
    # LECTURE
    # ------------------------------------------------------------------

    @property
    def failure_history(self) -> list[dict[str, Any]]:
        return self._failure_history

    @property
    def is_retry(self) -> bool:
        return self._is_retry

    @property
    def retry_count(self) -> int:
        return self._retry_count

    def get_failure_history(self) -> list[dict[str, Any]]:
        """Retourne l'historique (copie défensive)."""
        return list(self._failure_history)

    @property
    def revision_count(self) -> int:
        """Nombre de révisions autonomes déjà consommées."""
        return self._revision_count

    # ------------------------------------------------------------------
    # MUTATION
    # ------------------------------------------------------------------

    def record_failure(
        self,
        plan: str,
        error: str,
        issues: list[str],
    ) -> None:
        """Enregistre un échec et incrémente le compteur de retry."""
        self._failure_history.append({
            "plan": plan[:200],
            "error": error,
            "issues": issues if issues else ["No specific issues"],
        })

        if len(self._failure_history) > MAX_FAILURE_HISTORY:
            self._failure_history = self._failure_history[
                -MAX_FAILURE_HISTORY:
            ]

        self._retry_count = len(self._failure_history)
        self._is_retry = True

        self._logger.debug(
            "🔧 record_failure: _failure_history = %s",
            self._failure_history,
        )

    def record_success(self) -> None:
        """Réinitialise l'état en cas de succès."""
        self._failure_history = []
        self._is_retry = False
        self._retry_count = 0

        self._logger.debug("🔧 record_success: state reset")

    def record_revision(self) -> None:
        """Incrémente le compteur de révisions autonomes.

        Appelé par ``autonomous_bridge`` après chaque échec
        d'exécution qui déclenche une révision. Ne touche PAS à
        ``_failure_history`` ni à ``_retry_count`` : les deux
        mécaniques sont indépendantes (voir D9).
        """
        self._revision_count += 1
        self._logger.debug(
            "🔧 record_revision: _revision_count = %d",
            self._revision_count,
        )

    def reset_revisions(self) -> None:
        """Réinitialise le compteur de révisions (succès ou nouvelle
        itération)."""
        self._revision_count = 0
        self._logger.debug("🔧 reset_revisions: _revision_count = 0")

    # ------------------------------------------------------------------
    # CONTEXTE DE RETRY
    # ------------------------------------------------------------------

    def build_failure_context(self) -> str:
        """
        Construit le contexte textuel des échecs précédents
        pour le prompt du planner.
        """
        if not self._failure_history:
            return ""

        lines = [
            "",
            "",
            "## PREVIOUS ATTEMPTS (FAILED)",
            (
                "The following plans have already been attempted "
                "and failed. DO NOT repeat them."
            ),
            "",
        ]

        for i, entry in enumerate(self._failure_history, 1):
            lines.append(f"### Attempt {i}")
            lines.append(
                f"- Error: {entry.get('error', 'Unknown')}"
            )
            issues = entry.get("issues")
            if issues:
                lines.append(
                    f"- Issues: {', '.join(issues)}"
                )
            lines.append("")

        lines.append(
            "Based on these failures, propose a DIFFERENT plan "
            "that addresses the issues."
        )
        lines.append("")

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # INJECTION DANS LE CONTEXTE
    # ------------------------------------------------------------------

    def inject_into(self, ctx: Any) -> None:
        """Injecte l'état dans le contexte (pour le planner)."""
        if not hasattr(ctx, "data") or ctx.data is None:
            ctx.data = {}

        ctx.data["failure_history"] = self._failure_history
        ctx.data["is_retry"] = self._is_retry
        ctx.data["retry_count"] = self._retry_count

        self._logger.debug(
            "🔧 inject_into: failure_history length = %d",
            len(self._failure_history),
        )
