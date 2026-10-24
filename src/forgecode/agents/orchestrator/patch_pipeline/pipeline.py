# agents/orchestrator/patch_pipeline/pipeline.py

from __future__ import annotations

from typing import Any, Dict

from forgecode.core.logger import LoggerManager

from . import meta as meta_utils
from .applier import apply_patch as apply_patch_fn
from .backup import backup_file, rollback as rollback_fn
from .diff_generator import generate_diff
from .generator import generate_patch as generate_patch_fn
from .path_resolver import resolve_workspace_path
from .review import is_patch_accepted, run_review
from .tools_provider import get_tools

from .quality_gate import (
    merge_gate_into_review,
    run_quality_gate,
)
from forgecode.core.quality_config import get_quality_config

logger = LoggerManager.get_logger(__name__)


class PatchPipeline:
    """
    Pipeline de gestion des patches.

    Le patch est stocké dans le contexte d'exécution pour
    garantir l'isolation.
    """

    def __init__(
        self,
        tools: dict[str, Any],
        reviewer_strict: Any,
        min_score: float,
        backup_manager: Any,
        tool_registry: Any = None,
    ) -> None:
        self.tools = tools
        self.reviewer_strict = reviewer_strict
        self.min_score = min_score
        self.backup_manager = backup_manager
        # ToolRegistry (objet avec .execute()) pour le quality gate.
        # Fallback sur `tools` (dict) si non fourni — le quality gate
        # échouera alors silencieusement (compat tests legacy).
        self.tool_registry = (
            tool_registry if tool_registry is not None else tools
        )

    # ---------------------------------------------------------
    # Public entrypoint
    # ---------------------------------------------------------

    async def run(
        self,
        ctx: Any,
        path: str,
        args: Dict[str, Any],
    ):
        meta = meta_utils.new_meta()

        logger.info(
            "🔍 [PatchPipeline] Running patch pipeline for %s",
            path,
        )

        # 1-2. Résolution + validation de la cible
        resolved_path, error = self._resolve_target(ctx, path, meta)
        if error:
            return error, meta

        # 3. Récupération des tools
        gen_tool, apply_tool = get_tools(self.tools, meta)
        if gen_tool is None or apply_tool is None:
            return "ERROR: Missing tool", meta

        # 4. Backup
        if not backup_file(self.backup_manager, str(resolved_path), meta):
            return "ERROR: Backup failed", meta

        # 5-6. Génération + stockage
        patch, error = await self._generate_patch(
            ctx, gen_tool, resolved_path, args, meta
        )
        if error:
            return error, meta
        assert patch is not None

        self._store_patch(ctx, resolved_path, patch, meta)

        # 7-8. Application + diff + update metadata
        error = await self._apply_patch(
            ctx, apply_tool, patch, resolved_path, meta
        )
        if error:
            return error, meta

        # 9-10. Review + décision
        return await self._review_and_decide(ctx, meta)

    # ---------------------------------------------------------
    # Étapes du pipeline
    # ---------------------------------------------------------

    @staticmethod
    def _resolve_target(
        ctx: Any,
        path: str,
        meta: dict[str, Any],
    ) -> tuple[Any, str | None]:
        """
        Résout le chemin cible et vérifie que le fichier existe.

        Retourne (resolved_path, error).
        """
        resolved_path = resolve_workspace_path(ctx, path)
        if resolved_path is None:
            meta_utils.record(meta, "Invalid path")
            return None, "ERROR: Invalid path"

        meta["path"] = path
        meta["resolved_path"] = str(resolved_path)

        if not resolved_path.is_file():
            error = f"Target file does not exist: {resolved_path}"
            meta_utils.set_error(meta, error, "Target file not found")
            logger.error("🚨 [PatchPipeline] %s", error)
            return None, "ERROR: Target file not found"

        return resolved_path, None

    async def _generate_patch(
        self,
        ctx: Any,
        gen_tool: Any,
        resolved_path: Any,
        args: Dict[str, Any] | None,
        meta: dict[str, Any],
    ) -> tuple[str | None, str | None]:
        """
        Génère le patch via le générateur.

        Retourne (patch, error).
        """
        patch_args = dict(args or {})
        patch_args["path"] = str(resolved_path)

        patch = await generate_patch_fn(
            gen_tool=gen_tool,
            args=patch_args,
            meta=meta,
            workspace_root=getattr(ctx, "workspace_root", None),
        )
        if not patch:
            return None, "ERROR: No patch generated"

        return patch, None

    async def _apply_patch(
        self,
        ctx: Any,
        apply_tool: Any,
        patch: str,
        resolved_path: Any,
        meta: dict[str, Any],
    ) -> str | None:
        """
        Applique le patch, génère le diff et met à jour ctx.metadata.

        Retourne un message d'erreur ou None.
        """
        applied = await apply_patch_fn(
            apply_tool=apply_tool,
            patch=patch,
            ctx=ctx,
            meta=meta,
        )
        if not applied:
            rollback_fn(self.backup_manager, meta)
            return "ERROR: Patch application failed"

        generate_diff(self.backup_manager, str(resolved_path), meta)

        # ctx.metadata peut ne pas exister → sécuriser
        ctx_metadata = getattr(ctx, "metadata", None)
        if ctx_metadata is None:
            ctx.metadata = {}
            ctx_metadata = ctx.metadata
        ctx_metadata["last_patch"] = patch
        ctx_metadata["patch_diff"] = meta["patch_diff"]

        return None

    async def _review_and_decide(
        self,
        ctx: Any,
        meta: dict[str, Any],
    ) -> tuple[str, dict[str, Any]]:
        """
        Lance la review stricte, applique le quality gate,
        puis prend la décision finale.
        """
        review = await run_review(self.reviewer_strict, ctx, meta)
        if review is None:
            rollback_fn(self.backup_manager, meta)
            return "ERROR: ReviewStrict failed", meta

        # --- Quality gate (off / warn / strict) ---
        review = await self._apply_quality_gate(review, meta)
        # -----------------------------------------

        if is_patch_accepted(review, self.min_score):
            meta_utils.record(meta, "Patch accepted")
            logger.info("🔍 [PatchPipeline] Patch accepted")
            return "PATCH ACCEPTED", meta

        rollback_fn(self.backup_manager, meta)
        logger.warning(
            "⚠️ [PatchPipeline] Patch rejected ⚠️ → rollback executed"
        )
        return "REJECTED PATCH", meta

    # ---------------------------------------------------------
    # Quality gate
    # ---------------------------------------------------------

    async def _apply_quality_gate(
        self,
        review: dict[str, Any],
        meta: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Exécute le quality gate et fusionne son verdict dans review.

        - mode off   : pas d'appel
        - mode warn  : warnings visibles, patch accepté
        - mode strict: échec → patch rejeté (is_patch_accepted=False)
        """
        config = get_quality_config()
        if not config.enabled:
            return review

        changed_paths = _extract_changed_paths(meta)

        gate = await run_quality_gate(
            tools=self.tool_registry,
            config=config,
            changed_paths=changed_paths,
        )

        meta["quality_gate"] = _gate_to_meta(gate)

        return merge_gate_into_review(review, gate, config)

    # ---------------------------------------------------------
    # Internal
    # ---------------------------------------------------------

    @staticmethod
    def _store_patch(
        ctx: Any,
        resolved_path,
        patch: str,
        meta: dict[str, Any],
    ) -> None:
        """Stocke le patch dans l'orchestrateur ou, à défaut, le contexte."""
        patch_data = {
            "path": str(resolved_path),
            "patch": patch,
            "source_hash": meta.get("source_hash"),
            "target_hash": meta.get("target_hash"),
        }

        orchestrator = getattr(ctx, "orchestrator", None)
        if orchestrator is not None and hasattr(orchestrator, "set_last_patch"):
            orchestrator.set_last_patch(patch_data)
            logger.info(
                "🔍 [PatchPipeline] Stored patch in orchestrator for %s",
                resolved_path,
            )
        else:
            ctx.set_last_patch(patch_data)
            logger.info(
                "🔍 [PatchPipeline] Stored patch in context for %s",
                resolved_path,
            )

# ---------------------------------------------------------------------------
# QUALITY GATE HELPERS
# ---------------------------------------------------------------------------


def _extract_changed_paths(meta: dict[str, Any]) -> list[str]:
    """
    Déduit les chemins modifiés depuis meta du pipeline.

    Priorité :
        1. meta["path"] (renseigné par _resolve_target)
        2. vide (→ gate skipped)
    """
    path = meta.get("path")
    if isinstance(path, str) and path:
        return [path]
    return []


def _gate_to_meta(gate: Any) -> dict[str, Any]:
    """Sérialise le QualityGateResult pour meta."""
    return {
        "passed": gate.passed,
        "mode": gate.mode,
        "skipped": gate.skipped,
        "reason": gate.reason,
        "details": gate.details,
    }
