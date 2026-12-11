# agents/orchestrator/config.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class OrchestratorConfig:
    """
    Configuration de l'AgentOrchestrator.

    Regroupe tous les paramètres d'injection pour éviter
    les signatures à rallonge et faciliter les tests.
    """

    llm: Any = None
    tools: Any = None
    memory: Any = None
    procedural_memory: Any = None           # D34.2-03 : injection explicite (tests, custom)
    enable_procedural_memory: bool = False  # D34.2-03 : opt-in (SBERT ~400 MB)
    workspace_root: str = "workspace"
    min_score: int = 80

    # Agents optionnels (injection pour tests)
    planner: Any = None
    coding: Any = None
    debugger: Any = None
    reviewer: Any = None
    architect: Any = None
    analysis: Any = None

    # Composants optionnels
    context_manager: Any = None
    model_manager: Any = None

    # Bloc 31 chantier 2 (D11) — opt-in AutonomousPlanner.
    # False par défaut : le chemin classique (generate_plan →
    # prepare_plan → execute_plan) est inchangé au caractère près.
    # True : run_iteration délègue à autonomous_bridge.
    use_autonomous_planner: bool = False

    # D34.3-08 : autorise les objectifs ciblant des fichiers hors
    # workspace (ex: `/tmp/hello.txt`, tests externes). False par
    # défaut — garde-fou anti-hallucination actif.
    allow_unknown_files: bool = False

    def as_dict(self) -> dict[str, Any]:
        """Expose la config sous forme de dict (pour tests)."""
        return {
            "llm": self.llm,
            "tools": self.tools,
            "memory": self.memory,
            "procedural_memory": self.procedural_memory,
            "enable_procedural_memory": self.enable_procedural_memory,
            "workspace_root": self.workspace_root,
            "min_score": self.min_score,
            "planner": self.planner,
            "coding": self.coding,
            "debugger": self.debugger,
            "reviewer": self.reviewer,
            "architect": self.architect,
            "analysis": self.analysis,
            "context_manager": self.context_manager,
            "model_manager": self.model_manager,
        }
