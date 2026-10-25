# chat/commands/base.py

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from forgecode.chat.core.console import ForgeConsole
from forgecode.chat.ui.renderer import ChatRenderer


@dataclass
class CLIContext:
    """
    Contexte partagé par les commandes ForgeCode.
    """

    console: ForgeConsole | None
    renderer: ChatRenderer
    model_manager: Any | None = None

    prompts: dict[str, Any] = field(
        default_factory=dict
    )

    orchestrator: Any | None = None

    workspace_root: str = "workspace"
    memory: Any | None = None   # ← AJOUTER

    @classmethod
    def create(
        cls,
        renderer: ChatRenderer,
        model_manager: Any | None = None,
        workspace_root: str = "workspace",
        orchestrator: Any | None = None,
        memory: Any | None = None,
    ) -> "CLIContext":
        ctx = cls(
            console=None,
            renderer=renderer,
            model_manager=model_manager,
            workspace_root=workspace_root,
            orchestrator=orchestrator,
            memory=memory,
        )

        ctx.console = ForgeConsole.create(ctx)

        return ctx
