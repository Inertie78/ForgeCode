# agents/autonomous/iteration_loop.py

from forgecode.core.config import get_settings
from forgecode.core.logger import LoggerManager
from forgecode.utils.templates.engine import TemplateEngine


class AutonomousLoop:
    """
    Boucle autonome ForgeCode v3.
    """

    def __init__(self, orchestrator, template_engine=None, max_iters=6):
        self.orch = orchestrator
        self.tpl = template_engine or TemplateEngine(base_paths=["prompts/autonomous"])
        self.max_iters = max_iters
        self.settings = get_settings()
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

    # ---------------------------------------------------------
    # Step handlers
    # ---------------------------------------------------------

    def _handle_reviewer(self, ctx, review, timeline, result):
        self.logger.debug("🔧 _handle_reviewer CALLED")
        self.logger.debug(f"🔧 review: {review}")

        approve = review.get("approve", False)
        issues = review.get("issues", [])

        timeline.append(f"[Review] Approve={approve} Issues={issues}")

        if approve:
            self.logger.info("🔍 REVIEW APPROVED")
            self.orch.record_success()
            msg = self.tpl.render("AUTONOMOUS_PATCH_ACCEPTED", RESULT=result)
            return True, msg

        # Rejet → enregistrer l'échec dans l'orchestrateur
        self.logger.warning("⚠️ REVIEW REJECTED - recording failure")
        self.orch.record_failure(
            plan=str(result)[:200],
            error="Review rejected",
            issues=issues if issues else ["Review rejected"],
        )

        # Injecter l'état dans le contexte pour le planner
        self.orch.inject_autonomous_state(ctx)

        # Construire le message avec le contexte d'échec
        failure_context = self.orch.get_failure_context()
        issues_text = ", ".join(issues) if issues else "Review rejected"

        ctx.user_input = self.tpl.render(
            "AUTONOMOUS_PATCH_REJECTED",
            VERDICT="reject",
            COMMENTS=issues_text,
        ) + failure_context

        self.logger.info(f"🔍 [ITERATION] Review rejected, retry #{self.orch._retry_count}")
        return None

    def _handle_debugger(self, ctx, debug, timeline):
        fix_required = debug.get("fix_required", False)
        suggested_fix = debug.get("suggested_fix")

        timeline.append(f"[Debug] FixRequired={fix_required}")

        if fix_required:
            ctx.user_input = self.tpl.render(
                "AUTONOMOUS_DEBUG_FIX", FIX=suggested_fix
            )
            return True

        return None

    def _handle_success(self, ctx, result):
        self.orch.record_success()
        self.orch.inject_autonomous_state(ctx)
        msg = self.tpl.render("AUTONOMOUS_SUCCESS", RESULT=result)
        return True, msg

    def _handle_max_iterations(self, last_result):
        msg = self.tpl.render("AUTONOMOUS_MAX_ITERS", LAST_RESULT=last_result)
        return False, msg

    # ---------------------------------------------------------
    # Main loop
    # ---------------------------------------------------------

    async def run_iterations(self, ctx, timeline):
        patch_diff = ""
        tools_used = []
        last_tool = None
        last_result = ""

        self.logger.info("🔍 run_iterations STARTED")
        self.logger.debug(f"🔧 ctx.data before loop: {getattr(ctx, 'data', 'NO DATA')}")
        self.logger.debug(f"🔧 run_iterations: ctx id = {id(ctx)}")
        self.logger.debug(f"🔧 run_iterations: ctx.data id = {id(ctx.data)}")

        # Injecter l'état initial
        self.orch.inject_autonomous_state(ctx)

        for i in range(self.max_iters):
            self.logger.debug(f"🔧 ITERATION {i+1} START")
            self.logger.debug(f"🔧 ctx.data at iteration start: {getattr(ctx, 'data', 'NO DATA')}")

            self._log_iteration_start(timeline, i)

            if hasattr(ctx, "data") and ctx.data is not None:
                ctx.data["current_iteration"] = i + 1
                ctx.data["max_iterations"] = self.max_iters

            # Exécution complète du pipeline
            self.logger.debug(
                "🔧 BEFORE handle_with_meta: _failure_history = %s",
                self.orch._failure_history,
            )
            result, meta = await self.orch.handle_with_meta(ctx)
            self.logger.debug(
                "🔧 AFTER handle_with_meta: _failure_history = %s",
                self.orch._failure_history,
            )

            if self.settings.debug:
                self.logger.debug(f"🔧 [DEBUG] ITERATION RESULT={repr(result)}")
                self.logger.debug(f"🔧 [DEBUG] ITERATION META={meta}")

            last_result = result
            last_tool, patch_diff = self._update_meta_info(meta, timeline, tools_used)

            # 1) Reviewer
            review = meta.get("review_result")
            if review:
                out = self._handle_reviewer(ctx, review, timeline, result)
                if out:
                    success, msg = out
                    return success, msg, patch_diff, tools_used, last_tool
                continue

            # 2) Debugger
            debug = meta.get("debug_result")
            if debug:
                if self._handle_debugger(ctx, debug, timeline):
                    continue

            # 3) Succès
            if not self._looks_like_failure(result):
                success, msg = self._handle_success(ctx, result)
                return success, msg, patch_diff, tools_used, last_tool

        # Trop d'itérations
        return self._handle_max_iterations(last_result) + (patch_diff, tools_used, last_tool)

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    def _log_iteration_start(self, timeline, i):
        timeline.append(
            self.tpl.render("AUTONOMOUS_ITERATION", I=i + 1, MAX_ITERS=self.max_iters)
        )

    def _update_meta_info(self, meta, timeline, tools_used):
        timeline.extend(meta.get("timeline", []))
        if meta.get("tools_used"):
            tools_used.extend(meta["tools_used"])
        last_tool = meta.get("last_tool")
        patch_diff = meta.get("patch_diff", "")
        return last_tool, patch_diff

    def _looks_like_failure(self, text: str) -> bool:
        if not text:
            return True

        if isinstance(text, dict):
            if text.get("success") is False:
                return True
            if text.get("error"):
                return True
            return False

        t = text.lower()

        if "approve" in t or "approved" in t:
            return False

        if text.strip().startswith("diff --git"):
            return False

        failure_keywords = [
            "error:",
            "exception",
            "traceback",
            "failed:",
            "fatal",
            "panic",
            "rejected",
            "reject",
            "issue",
        ]

        return any(k in t for k in failure_keywords)
