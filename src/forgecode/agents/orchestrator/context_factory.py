# agents/orchestrator/context_factory.py

from __future__ import annotations
from forgecode.agents.core.base_agent import AgentContext
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)

class ContextFactory:
    """
    Crée un AgentContext aligné ForgeCode :
    - inclut data={}
    - inclut apply_fix()
    - compatible avec le pipeline autonome
    """

    def __init__(self, workspace_root):
        self.workspace_root = workspace_root
        self._orchestrator = None  # Sera défini plus tard
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

    def set_orchestrator(self, orchestrator):
        # === DEBUG ===
        self.logger.debug(f"🔧 CONTEXT_FACTORY.set_orchestrator() called with {orchestrator}")
        # === FIN DEBUG ===
        self._orchestrator = orchestrator

    def create(self, user_input, history=None):
        # === DEBUG ===
        self.logger.debug(f"🔧 CONTEXT_FACTORY.create() - orchestrator = {self._orchestrator}")
        # === FIN DEBUG ===
        ctx = AgentContext(
            user_input=user_input,
            history=history or [],
            workspace_root=self.workspace_root,
            metadata={},
            orchestrator=self._orchestrator,
        )

        # Ajout d'une méthode apply_fix() directement sur l'instance
        def apply_fix(fix: dict):
            """
            Applique un correctif produit par DebuggerAgent.
            - merge dans ctx.data
            - peut modifier user_input si nécessaire
            - met à jour last_result
            """
            if not isinstance(fix, dict):
                return

            # Stocker le correctif
            ctx.data["fix"] = fix

            # Mise à jour du user_input si le fix le demande
            if "new_user_input" in fix:
                ctx.user_input = fix["new_user_input"]

            # Mise à jour du plan si le fix le demande
            if "new_plan" in fix:
                ctx.data["plan"] = fix["new_plan"]

            # Mise à jour du last_result pour le reviewer/debugger
            ctx.last_result = fix

        # Injection dynamique
        ctx.apply_fix = apply_fix

        return ctx
