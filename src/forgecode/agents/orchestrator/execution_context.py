# agents/orchestrator/execution_context.py

from __future__ import annotations

from .backup_manager import FileBackupManager
from .metadata import new_meta


class ExecutionContext:
    """
    Contexte d'exécution d'un plan.

    Contient :
        - meta : métadonnées du pipeline
        - metadata : alias utilisé par les agents
        - last_result : résultat du dernier step
        - backup : gestionnaire de sauvegardes
        - tools : outils disponibles
        - workspace_root : racine du workspace
        - user_input : demande utilisateur
    """

    def __init__(
        self,
        orch,
    ):
        # ---------------------------------------------------------
        # Metadata
        # ---------------------------------------------------------

        base_meta = new_meta()

        base_meta.update(
            {
                "last_patch": None,
                "patch_diff": "",
                "last_error": "",
                "tools_used": [],
                "last_tool": None,
                "review_result": None,
                "debug_result": None,
                "reviewer_verdict": None,
                "debugger_verdict": None,
                "rollback": False,
                "errors_detected": 0,
                "debugger_fix_applied": False,
                "retry_count": 0,
            }
        )

        self.meta = base_meta

        # Alias utilisé par les agents.
        self.metadata = self.meta

        # ---------------------------------------------------------
        # Runtime state
        # ---------------------------------------------------------

        self.last_result = None

        self.user_input = ""

        # ---------------------------------------------------------
        # Workspace
        # ---------------------------------------------------------

        self.workspace_root = getattr(
            orch,
            "workspace_root",
            "workspace",
        )

        # ---------------------------------------------------------
        # Backup manager
        # ---------------------------------------------------------

        existing_backup = getattr(
            orch,
            "backup_manager",
            None,
        )

        if existing_backup is not None:
            self.backup = existing_backup
        else:
            self.backup = FileBackupManager()

        # ---------------------------------------------------------
        # Tools
        # ---------------------------------------------------------

        self.tools = getattr(
            orch,
            "tools",
            {},
        )

        self.plan = None
