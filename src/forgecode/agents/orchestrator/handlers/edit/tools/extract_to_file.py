# agents/orchestrator/handlers/edit/tools/extract_to_file.py

"""
Handler pour extract_to_file.

Contrairement aux autres handlers EDIT qui délèguent entièrement au
tool, ce handler a une responsabilité supplémentaire : écrire le
contenu retourné par le tool dans le fichier cible.

Flow :
    1. Valider source / target / instructions
    2. Appeler tool.run(source, target, instructions, language)
    3. Récupérer le contenu généré (result.output)
    4. Écrire le contenu dans target (création, pas de backup)
    5. Exécuter le quality gate sur le fichier créé
    6. Retourner JSON de succès

Le tool ne touche PAS le système de fichiers côté target : il lit
uniquement la source et appelle le LLM. L'écriture est la
responsabilité du handler, ce qui garantit la cohérence avec le
backup manager, le reviewer et le quality gate.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.core.quality_config import get_quality_config

from ..constants import (
    INSTRUCTIONS_KEY,
    LANGUAGE_KEY,
    SOURCE_KEY,
    TARGET_KEY,
    TIMELINE_EXTRACT_TO_FILE_TEMPLATE,
)
from .base import BaseEditTool, ValidationError


logger = LoggerManager.get_logger(__name__)


class ExtractToFileHandler(BaseEditTool):
    """Handler pour extract_to_file."""

    @property
    def tool_name(self) -> str:
        return "extract_to_file"

    # ------------------------------------------------------------------
    # VALIDATION
    # ------------------------------------------------------------------

    def validate(
        self,
        step: dict[str, Any],
    ) -> ValidationError | None:
        source = step.get(SOURCE_KEY, "")
        if not source:
            return ValidationError(
                f"Missing 'source' for {self.tool_name}",
            )

        target = step.get(TARGET_KEY, "")
        if not target:
            return ValidationError(
                f"Missing 'target' for {self.tool_name}",
            )

        instructions = step.get(INSTRUCTIONS_KEY, "")
        if not instructions:
            return ValidationError(
                f"Missing 'instructions' for {self.tool_name}",
            )

        if source == target:
            return ValidationError(
                "'source' and 'target' must be different files "
                f"for {self.tool_name}",
                error_type="invalid_argument",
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
            "source": step.get(SOURCE_KEY, ""),
            "target": step.get(TARGET_KEY, ""),
            "instructions": step.get(INSTRUCTIONS_KEY, ""),
        }

        # Language optionnel
        language = step.get(LANGUAGE_KEY)
        if language:
            args["language"] = language

        return args

    # ------------------------------------------------------------------
    # TIMELINE
    # ------------------------------------------------------------------

    def get_timeline_message(
        self,
        step: dict[str, Any],
    ) -> str:
        return TIMELINE_EXTRACT_TO_FILE_TEMPLATE.format(
            source=step.get(SOURCE_KEY, ""),
            target=step.get(TARGET_KEY, ""),
        )

    # ------------------------------------------------------------------
    # OVERRIDE run() — écriture du fichier cible
    # ------------------------------------------------------------------

    async def run(
        self,
        orch: Any,
        step: dict[str, Any],
        meta: dict[str, Any],
    ) -> str:
        """
        Exécute le tool, écrit le contenu dans target,
        puis exécute le quality gate sur le fichier créé.

        Étapes supplémentaires par rapport à BaseEditTool.run() :
            - écriture effective du fichier target
            - exécution du quality gate sur target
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
                "💥 [ExtractToFile] Tool crashed: %s", exc
            )
            return self.build_error(
                str(exc),
                "edit_execution_error",
            )

        # 4. Vérification du résultat
        if not self._is_success(result):
            return self.build_failure(result, step)

        content = self._extract_content(result)
        if content is None:
            return self.build_error(
                "Tool returned success but no content in output",
                "invalid_tool_result",
            )

        # 5. Écriture effective du fichier cible
        write_error = self._write_target(
            orch=orch,
            step=step,
            content=content,
        )
        if write_error is not None:
            return self.build_error(write_error, "write_failed")

        # 6. Quality gate sur le fichier créé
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
        """
        Exécute le quality gate sur le fichier cible.

        Retourne None si OK ou si le mode est off/warn.
        Retourne un message d'erreur si mode strict + échec.

        Le résultat est stocké dans meta["quality_gate"] pour audit.
        """
        config = get_quality_config()

        # Mode off : skip total
        if not config.enabled:
            return None

        tools = getattr(orch, "tools", None)
        if tools is None:
            logger.debug(
                "🔧 [ExtractToFile] No tools, skipping quality gate"
            )
            return None

        target = step.get(TARGET_KEY, "")
        if not target:
            return None  # déjà validé plus haut

        # Import local pour éviter les cycles
        # (quality_gate importe des tools qui peuvent importer ce module)
        from forgecode.agents.orchestrator.patch_pipeline.quality_gate import (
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
                "⚠️ [ExtractToFile] Quality gate crashed for %s: %s",
                target, exc,
            )
            return None  # on ne bloque pas sur un crash du gate

        # Enregistrer le résultat dans meta (audit)
        meta["quality_gate"] = {
            "passed": gate.passed,
            "mode": gate.mode,
            "skipped": gate.skipped,
            "reason": gate.reason,
            "details": gate.details,
        }

        if gate.passed:
            logger.info(
                "✅ [ExtractToFile] Quality gate passed for %s",
                target,
            )
            return None

        # Échec
        if config.strict:
            logger.warning(
                "🔴 [ExtractToFile] Quality gate REJECTED %s :\n%s",
                target, gate.reason,
            )
            return f"Quality gate failed for {target}: {gate.reason}"

        # Mode warn : on log mais on accepte
        logger.info(
            "🟡 [ExtractToFile] Quality gate warnings (warn) %s :\n%s",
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
        content: str,
    ) -> str | None:
        """
        Écrit le contenu dans le fichier target.

        Retourne None si succès, un message d'erreur sinon.
        """
        target = step.get(TARGET_KEY, "")
        if not target:
            return "Missing 'target' for write"

        # Résoudre le chemin via la sandbox
        sandbox = self._get_sandbox(orch)
        if sandbox is None:
            return "Sandbox unavailable for writing target"

        try:
            target_path = Path(sandbox.resolve(target)).resolve()
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return f"Invalid target path: {exc}"

        # Vérifier que le chemin reste dans la sandbox
        try:
            target_path.relative_to(Path(sandbox.root).resolve())
        except (OSError, ValueError):
            return f"Target path escapes sandbox: {target}"

        # Créer le dossier parent si nécessaire
        try:
            target_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return f"Failed to create parent directory: {exc}"

        # Écrire le contenu (avec trailing newline)
        normalized = content if content.endswith("\n") else content + "\n"
        try:
            target_path.write_text(normalized, encoding="utf-8")
        except OSError as exc:
            return f"Failed to write target: {exc}"

        logger.info(
            "🔍 [ExtractToFile] Wrote %d chars to %s",
            len(normalized), target,
        )
        return None

    def _get_sandbox(self, orch: Any) -> Any | None:
        """Récupère la sandbox depuis l'orchestrateur."""
        # Essai 1 : attribut direct
        sandbox = getattr(orch, "sandbox", None)
        if sandbox is not None:
            return sandbox

        # Essai 2 : via components
        components = getattr(orch, "components", None)
        if components is not None:
            sandbox = getattr(components, "sandbox", None)
            if sandbox is not None:
                return sandbox

            # Essai 3 : via context_manager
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
        """Détermine si un résultat de tool est un succès."""
        if hasattr(result, "success"):
            return bool(result.success)
        return True

    @staticmethod
    def _extract_content(result: Any) -> str | None:
        """Extrait le contenu du output du tool."""
        output = getattr(result, "output", None)
        if isinstance(output, str) and output:
            return output
        return None

    def build_success(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Format de succès pour extract_to_file."""
        content = self._extract_content(result)
        return json.dumps(
            {
                "success": True,
                "message": "File extracted",
                "source": step.get(SOURCE_KEY, ""),
                "target": step.get(TARGET_KEY, ""),
                "instructions": step.get(INSTRUCTIONS_KEY, ""),
                "content_length": len(content) if content else 0,
            },
            ensure_ascii=False,
        )

    def build_failure(
        self,
        result: Any,
        step: dict[str, Any],
    ) -> str:
        """Format d'échec pour extract_to_file."""
        return json.dumps(
            {
                "success": False,
                "error": getattr(result, "error", "Unknown error"),
                "source": step.get(SOURCE_KEY, ""),
                "target": step.get(TARGET_KEY, ""),
            },
            ensure_ascii=False,
        )
