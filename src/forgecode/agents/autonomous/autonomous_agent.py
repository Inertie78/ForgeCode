# agents/autonomous/autonomous_agent.py

from __future__ import annotations

from forgecode.agents.core.base_agent import AgentContext
from forgecode.utils.templates.engine import TemplateEngine

from .refactor_detector import RefactorDetector
from .iteration_loop import AutonomousLoop
from .output_builder import OutputBuilder
from forgecode.core.logger import LoggerManager

class AutonomousAgent:
    def __init__(
        self,
        orchestrator,
        max_iters: int = 6,
    ):
        self.logger = LoggerManager.get_logger(self.__class__.__name__)
        self.orch = orchestrator
        self.templates = TemplateEngine()
        self.detector = RefactorDetector()
        self.loop = AutonomousLoop(
            orchestrator,
            self.templates,
            max_iters,
        )
        self.output = OutputBuilder()


    async def run(
        self,
        user_input: str,
        history,
    ):
        # Création du contexte SANS "data"
        ctx = AgentContext(
            user_input=user_input,
            history=history,
            workspace_root=self.orch.context_manager.workspace_root,
            metadata={},
        )

        # Ajout propre et compatible avec tout le projet
        ctx.data = {}

        self.logger.debug(f"🔧 autonomous_agent.run: ctx id = {id(ctx)}")
        self.logger.debug(f"🔧 autonomous_agent.run: ctx.data id = {id(ctx.data)}")

        timeline = []

        # Détection refactor
        if self.detector.detect(user_input):
            timeline.append(
                self.templates.render(
                    "AUTONOMOUS_REFACTOR_DETECTED"
                )
            )

            arch_plan = await self.orch.architect.run(ctx)

            ctx.metadata["architect_plan"] = arch_plan

            timeline.append(
                self.templates.render(
                    "AUTONOMOUS_ARCH_PLAN"
                )
            )

        # Boucle autonome
        (
            _,
            msg,
            patch_diff,
            tools_used,
            last_tool,
        ) = await self.loop.run_iterations(
            ctx,
            timeline,
        )

        return self.output.build(
            msg,
            timeline,
            patch_diff,
            tools_used,
            last_tool,
        )
