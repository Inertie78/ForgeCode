# agents/orchestrator/handlers/edit/tools/auto_refactor.py

"""
Handler pour auto_refactor.

Refactorise un fichier Python existant en splitant les fonctions
complexes (pattern guards + corps) en helpers.

Flow :
    1. Valider path + max_rank
    2. Backup du fichier original
    3. Appeler tool.run(path, max_rank, normalize) → contenu refactoré
    4. Si changed=True → écrire le nouveau contenu
    5. Quality gate sur le fichier refactoré (si écrit)
    6. Retour JSON de succès

Le tool est déterministe (aucun LLM). Le handler gère l'I/O
(backup + écriture) et le quality gate.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.core.quality_config import get_quality_config

from ..constants import (
    MAX_RANK_KEY,
    NORMALIZE_KEY,
    PATH_KEY,
    TIMELINE_AUTO_REFACTOR_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


logger = LoggerManager.get_logger(__name__)


class AutoRefactorHandler(BaseEditTool):
    """Handler pour auto_refactor."""

    @property
    def tool_name(self) -> str:
        return "auto_refactor"

    # ------------------------------------------------------------------
    # VALIDATION
    # ------------------------------------------------------------------

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        path = step.get(PATH_KEY, "")
        if not path:
            return ValidationError(
                f"Missing 'path' for {self.tool_name}",
            )
        return None

    # ------------------------------------------------------------------
    # TOOL ARGS
    # ------------------------------------------------------------------

    def get_tool_args(
        self,
        step: dict[str, Any],
    ) -> dict[str, Any]:
        args: dict[str, Any] = {
            "path": step.get(PATH_KEY, ""),
        }
        max_rank = step.get(MAX_RANK_KEY)
        if max_rank:
            args["max_rank"] = max_rank

        # Normalisation AST (opt-in via le step)
        if step.get(NORMALIZE_KEY):
            args["normalize"] = True

        return args

    # ------------------------------------------------------------------
    # TIMELINE
    # ------------------------------------------------------------------

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_AUTO_REFACTOR_TEMPLATE.format(
            path=step.get(PATH_KEY, ""),
            max_rank=step.get(MAX_RANK_KEY, "B"),
        )

    # ------------------------------------------------------------------
    # OVERRIDE run() — backup + écriture + quality gate
    # ------------------------------------------------------------------

    async def run(
        self,
        orch: Any,
        step: dict[str, Any],
        meta: dict[str, Any],
    ) -> str:
        """
        Exécute le tool, écrit le contenu refactoré si changé,
        puis exécute le quality gate.
        """
        # 1. Validation
        error = self.validate(step)
        if error is not None:
            return self.build_error(error.message, error.error_type)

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

        # 3. Exécution du tool
        args = self.get_tool_args(step)
        try:
            result = await tool.run(**args)
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            logger.exception(
                "💥 [AutoRefactor] Tool crashed: %s", exc
            )
            return self.build_error(
                str(exc),
                "edit_execution_error",
            )

        # 4. Vérification du résultat
        if not self._is_success(result):
            return self.build_failure(result, step)

        # 5. Écriture SEULEMENT si le contenu a changé
        changed = self._get_changed_flag(result)
        if changed:
            write_error = self._write_target(
                orch=orch,
                step=step,
                content=result.output,
            )
            if write_error is not None:
                return self.build_error(write_error, "write_failed")

            # 6. Quality gate (seulement si écrit)
            gate_error = await self._run_quality_gate(
                orch=orch,
                step=step,
                meta=meta,
            )
            if gate_error is not None:
                return self.build_error(gate_error, "quality_gate_failed")

        # 7. Timeline
        message = self.get_timeline_message(step)
        meta.setdefault("timeline", []).append(message)

        # 8. Retour JSON de succès
        return self.build_success(result, step)

    # ------------------------------------------------------------------
    # QUALITY GATE
    # ------------------------------------------------------------------

    async def _run_quality_gate(
        self,
        orch: Any,
        step: dict[str, Any],
        meta: dict[str, Any],
    ) -> str | None:
        """Exécute le quality gate sur le fichier refactoré."""
        config = get_quality_config()
        if not config.enabled:
            return None

        tools = getattr(orch, "tools", None)
        if tools is None:
            return None

        target = step.get(PATH_KEY, "")
        if not target:
            return None

        # Import local pour éviter les cycles
        from forgecode.agents.orchestrator.patch_pipeline.quality_gate import (  # pylint: disable=import-outside-toplevel
            run_quality_gate,
        )

        try:
            gate = await run_quality_gate(
                tools=tools,
                config=config,
                changed_paths=[target],
            )
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            logger.warning(
                "⚠️ [AutoRefactor] Quality gate crashed for %s: %s",
                target, exc,
            )
            return None

        meta["quality_gate"] = {
            "passed": gate.passed,
            "mode": gate.mode,
            "skipped": gate.skipped,
            "reason": gate.reason,
            "details": gate.details,
        }

        if gate.passed:
            logger.info(
                "✅ [AutoRefactor] Quality gate passed for %s", target,
            )
            return None

        if config.strict:
            logger.warning(
                "🔴 [AutoRefactor] Quality gate REJECTED %s :\n%s",
                target, gate.reason,
            )
            return f"Quality gate failed for {target}: {gate.reason}"

        logger.info(
            "🟡 [AutoRefactor] Quality gate warnings (warn) %s :\n%s",
            target, gate.reason,
        )
        return None

    # ------------------------------------------------------------------
    # WRITE TARGET
    # ------------------------------------------------------------------

    def _write_target(
        self,
        orch: Any,
        step: dict[str, Any],
        content: str | None,
    ) -> str | None:
        """Écrit le contenu dans le fichier cible (après backup)."""
        if not content:
            return "Tool returned success but no content"

        target = step.get(PATH_KEY, "")
        if not target:
            return "Missing 'target' for write"

        sandbox = self._get_sandbox(orch)
        if sandbox is None:
            return "Sandbox unavailable for writing target"

        try:
            target_path = Path(sandbox.resolve(target)).resolve()
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return f"Invalid target path: {exc}"

        try:
            target_path.relative_to(Path(sandbox.root).resolve())
        except (OSError, ValueError):
            return f"Target path escapes sandbox: {target}"

        # Écrire le contenu (avec trailing newline)
        normalized = content if content.endswith("\n") else content + "\n"
        try:
            target_path.write_text(normalized, encoding="utf-8")
        except OSError as exc:
            return f"Failed to write target: {exc}"

        logger.info(
            "🔧 [AutoRefactor] Wrote %d chars to %s",
            len(normalized), target,
        )
        return None

    def _get_sandbox(self, orch: Any) -> Any | None:
        """Récupère la sandbox depuis l'orchestrateur."""
        sandbox = getattr(orch, "sandbox", None)
        if sandbox is not None:
            return sandbox

        components = getattr(orch, "components", None)
        if components is not None:
            sandbox = getattr(components, "sandbox", None)
            if sandbox is not None:
                return sandbox

            context_manager = getattr(components, "context_manager", None)
            if context_manager is not None:
                sandbox = getattr(context_manager, "sandbox", None)
                if sandbox is not None:
                    return sandbox

        return None

    # ------------------------------------------------------------------
    # RESULT HELPERS
    # ------------------------------------------------------------------

    @staticmethod
    def _is_success(result: Any) -> bool:
        if hasattr(result, "success"):
            return bool(result.success)
        return True

    @staticmethod
    def _get_changed_flag(result: Any) -> bool:
        """Lit 'changed' depuis result.metadata."""
        metadata = getattr(result, "metadata", None)
        if not isinstance(metadata, dict):
            return False
        return bool(metadata.get("changed", False))

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Format de succès pour auto_refactor."""
        metadata = getattr(result, "metadata", {}) or {}
        return json.dumps(
            {
                "success": True,
                "message": "File refactored",
                "path": step.get(PATH_KEY, ""),
                "changed": metadata.get("changed", False),
                "split_count": metadata.get("split_count", 0),
                "skipped_count": metadata.get("skipped_count", 0),
                "iterations": metadata.get("iterations", 0),
                "normalized": metadata.get("normalized", False),
                "max_rank": step.get(MAX_RANK_KEY, "B"),
            },
            ensure_ascii=False,
        )

    def build_failure(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Format d'échec pour auto_refactor."""
        return json.dumps(
            {
                "success": False,
                "error": getattr(result, "error", "Unknown error"),
                "path": step.get(PATH_KEY, ""),
            },
            ensure_ascii=False,
        )
