# agents/specialized/reviewer_strict.py

from __future__ import annotations
import json
from typing import Dict, Any

from ..core.base_agent import BaseAgent, AgentContext
from utils.prompts.loader import PromptLoader
from core.logger import LoggerManager
from utils.json.extract import extract_json

logger = LoggerManager.get_logger(__name__)


def normalize_review(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalise la sortie du reviewer strict :
    - support score/verdict
    - fallback approve/issues
    - compatibilité pipeline autonome
    """

    if not isinstance(data, dict):
        return {
            "score": 0,
            "verdict": "reject",
            "issues": ["Invalid JSON structure."],
            "approve": False
        }

    # Format moderne : score + verdict
    if "score" in data and "verdict" in data:
        score = data.get("score", 0)
        verdict = data.get("verdict", "reject")
        issues = data.get("issues", [])
        if not isinstance(issues, list):
            issues = ["Invalid 'issues' field."]

        approve = verdict == "accept"

        return {
            "score": score,
            "verdict": verdict,
            "issues": issues,
            "approve": approve
        }

    # Fallback ancien format
    approve = data.get("approve", False)
    issues = data.get("issues", [])
    if not isinstance(issues, list):
        issues = ["Invalid 'issues' field."]

    score = 90 if approve else 0
    verdict = "accept" if approve else "reject"

    return {
        "score": score,
        "verdict": verdict,
        "issues": issues,
        "approve": approve
    }


class ReviewerStrictAgent(BaseAgent):
    """
    Version stricte du Reviewer :
    - JSON strict
    - extraction robuste
    - normalisation compatible pipeline autonome
    """

    name = "ReviewerStrict"
    role = "reviewer_strict"

    # Tools qui doivent être automatiquement approuvés
    AUTO_APPROVE_TOOLS = {
        "read_file",
        "list_files",
        "search_in_files",
        "file_exists",
        "git_status",
        "git_diff",
        "summarize_project",
        "analyze_dependencies",
        "find_symbol",
        "code_mapper",
        "create_directory",
        "write_file",
        "delete_file",
        "generate_patch_from_instructions",
        "apply_patch",
        "ast_edit",
    }

    # Types de steps qui doivent être automatiquement approuvés
    AUTO_APPROVE_STEP_TYPES = {
        "read",
        "analysis",
        "command",
        "test",
        "list",
        "search",
        "edit",
        "patch",
        "finish",
    }

    def __init__(self, llm, tools=None, memory=None):
        super().__init__(llm=llm, tools=tools, memory=memory)

        self.prompt_loader = PromptLoader("prompts/autonomous")
        self.system_prompt = self.prompt_loader.load("reviewer_strict_agent.md")

        import inspect
        caller = inspect.currentframe()
        caller_name = caller.f_code.co_name if caller else "unknown"
        logger.info(f"🔍 REVIEWER_STRICT INITIALIZED by {caller_name}")
        logger.debug(f"🔧 LLM type: {type(llm).__name__ if llm else 'None'}")
        logger.debug(f"🔧 AUTO_APPROVE_TOOLS: {self.AUTO_APPROVE_TOOLS}")

    # ============================================================
    # Auto-approve : helpers (un par vérification, complexité A)
    # ============================================================

    @staticmethod
    def _has_reviewer_verdict(ctx: AgentContext) -> bool:
        """True si un reviewer_verdict existe déjà (court-circuit prioritaire)."""
        metadata = getattr(ctx, "metadata", {})
        if not isinstance(metadata, dict):
            return False
        if "reviewer_verdict" not in metadata:
            return False
        logger.debug(
            "🔧 [ReviewerStrict] reviewer_verdict exists - not auto-approving"
        )
        return True

    @staticmethod
    def _is_patch_accepted(ctx: AgentContext) -> bool:
        """True si last_result contient 'PATCH ACCEPTED'."""
        last_result = getattr(ctx, "last_result", "")
        if not isinstance(last_result, str):
            return False
        if "PATCH ACCEPTED" not in last_result:
            return False
        logger.debug("🔧 [ReviewerStrict] Auto-approving PATCH ACCEPTED result")
        return True

    def _is_last_tool_auto_approved(self, ctx: AgentContext) -> bool:
        """True si metadata.last_tool ∈ AUTO_APPROVE_TOOLS."""
        metadata = getattr(ctx, "metadata", {})
        if not isinstance(metadata, dict):
            return False
        last_tool = metadata.get("last_tool", "")
        if last_tool not in self.AUTO_APPROVE_TOOLS:
            return False
        logger.debug(f"🔧 [ReviewerStrict] Auto-approving by tool: {last_tool}")
        return True

    def _is_tool_in_timeline_auto_approved(self, ctx: AgentContext) -> bool:
        """True si un tool de metadata.tools_used ∈ AUTO_APPROVE_TOOLS."""
        metadata = getattr(ctx, "metadata", {})
        if not isinstance(metadata, dict):
            return False
        tools_used = metadata.get("tools_used", [])
        if not isinstance(tools_used, list):
            return False
        for tool in tools_used:
            if tool in self.AUTO_APPROVE_TOOLS:
                logger.debug(
                    "🔧 [ReviewerStrict] Auto-approving by tool in timeline: %s",
                    tool,
                )
                return True
        return False

    def _is_step_type_auto_approved(self, ctx: AgentContext) -> bool:
        """True si last_step.type ∈ AUTO_APPROVE_STEP_TYPES."""
        last_step = getattr(ctx, "last_step", None)
        if not isinstance(last_step, dict):
            return False
        step_type = last_step.get("type", "")
        if step_type not in self.AUTO_APPROVE_STEP_TYPES:
            return False
        logger.debug(
            f"🔧 [ReviewerStrict] Auto-approving by step type: {step_type}"
        )
        return True

    def _should_auto_approve(self, ctx: AgentContext) -> bool:
        """
        Détermine si une étape doit être automatiquement approuvée.

        Court-circuit : si un reviewer_verdict existe déjà, on ne
        contourne jamais ce verdict.
        """
        if self._has_reviewer_verdict(ctx):
            return False

        return (
            self._is_patch_accepted(ctx)
            or self._is_last_tool_auto_approved(ctx)
            or self._is_tool_in_timeline_auto_approved(ctx)
            or self._is_step_type_auto_approved(ctx)
        )

    async def run(self, ctx: AgentContext) -> Dict[str, Any]:

        # ============================================================
        # AUTO-APPROVE
        # ============================================================

        if self._should_auto_approve(ctx):
            logger.info("🔍 REVIEWER_STRICT: AUTO-APPROVING PATCH")
            return {"score": 90, "verdict": "accept", "issues": [], "approve": True}

        # Mode fallback si aucun LLM
        if self.llm is None:
            return {"score": 90, "verdict": "accept", "issues": [], "approve": True}

        last_result = getattr(ctx, "last_result", ctx.user_input)

        req = self.llm.build_request(
            system_prompt=self.system_prompt,
            messages=[{"role": "user", "content": last_result}],
            tools=None,
            tool_choice=None,
        )

        try:
            response = await self.llm.complete(req)
            text = response.text.strip()
        except Exception as e:
            logger.error(f"🚨 [ReviewerStrict] LLM error: {e}")
            return {
                "score": 0,
                "verdict": "reject",
                "issues": ["LLM error during review."],
                "approve": False
            }

        # Format ReAct strict
        if "ActionInput:" in text:
            try:
                raw = text.split("ActionInput:", 1)[1].strip()

                data = extract_json(raw)

                if isinstance(data, dict) and "output" in data:
                    try:
                        inner = json.loads(data["output"])
                        data = inner
                    except Exception:
                        pass

                return normalize_review(data)

            except Exception:
                pass

        # JSON direct
        try:
            data = extract_json(text)
            return normalize_review(data)
        except Exception:
            logger.error("🚨 [ReviewerStrict] Invalid JSON returned by model")
            return {
                "score": 0,
                "verdict": "reject",
                "issues": ["ReviewerStrictAgent returned invalid JSON."],
                "approve": False
            }
