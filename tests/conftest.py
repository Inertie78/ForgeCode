# tests/conftest.py

from __future__ import annotations

import pytest

from forgecode.agents.core.base_agent import AgentContext
from forgecode.agents.orchestrator.tool_registry import ToolRegistry
from forgecode.agents.orchestrator.base import AgentOrchestrator

from forgecode.models.core.base import (
    BaseLLM,
    LLMConfig,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
)


# ============================================================================
# DUMMY LLM
# ============================================================================


class DummyLLM(BaseLLM):
    """
    LLM minimal utilisé pour les tests AST.

    Renvoie un plan JSON strict contenant une étape ast_edit.
    """

    def __init__(self, file_path: str) -> None:
        super().__init__(
            LLMConfig(
                model_name="dummy",
                temperature=0.0,
                max_tokens=256,
                top_p=1.0,
                stop=None,
                extra={},
            )
        )

        self.file_path = file_path

    async def complete(
        self,
        request: CompletionRequest,
    ) -> CompletionResponse:

        messages = getattr(request, "messages", []) or []

        prompt = "\n".join(
            str(message.get("content", ""))
            for message in messages
            if isinstance(message, dict)
        )

        # --------------------------------------------------------------
        # DEBUGGER
        # --------------------------------------------------------------

        if "Last execution result:" in prompt:
            return CompletionResponse(
                text="""
                {
                    "fix_required": true,
                    "fix_applied": true,
                    "suggested_fix": "Retry the AST rename after rollback."
                }
                """
            )

        # --------------------------------------------------------------
        # PLANNER
        # --------------------------------------------------------------

        text = f"""
        {{
            "goal": "rename foo to bar",
            "steps": [
                {{
                    "type": "ast_edit",
                    "path": "{self.file_path}",
                    "language": "python",
                    "operation": "rename_symbol",
                    "target": {{
                        "symbol": "foo",
                        "new_name": "bar"
                    }}
                }}
            ]
        }}
        """

        return CompletionResponse(text=text)

    async def stream_completion(
        self,
        request: CompletionRequest,
    ):
        yield ""

    async def embed(
        self,
        request: EmbeddingsRequest,
    ) -> EmbeddingsResponse:
        return EmbeddingsResponse(
            embeddings=[[0.0]],
            raw=None,
        )


# ============================================================================
# CONTEXT
# ============================================================================


@pytest.fixture
def ctx(tmp_path):
    return AgentContext(
        user_input="test",
        history=[],
        workspace_root=str(tmp_path),
        metadata={},
    )


# ============================================================================
# TOOL REGISTRY
# ============================================================================


@pytest.fixture
def tool_registry(ctx):
    return ToolRegistry(context=ctx)


# ============================================================================
# ORCHESTRATOR
# ============================================================================


@pytest.fixture
def orch(tool_registry, ctx, tmp_path, monkeypatch):
    file_path = tmp_path / "sample.py"

    orchestrator = AgentOrchestrator(
        llm=DummyLLM(str(file_path)),
        tools=tool_registry,
        workspace_root=ctx.workspace_root,
    )

    # 🎯 NOUVEAU : mocker le reviewer pour éviter l'appel Ollama
    async def fake_review_step(*args, **kwargs):
        """Faux reviewer : approuve toujours."""
        return None

    monkeypatch.setattr(
        "forgecode.agents.orchestrator.step_dispatcher.handle_review_step",
        fake_review_step,
    )

    class OrchestratorWrapper:
        async def handle(self, context):
            return await orchestrator.handle_with_meta(context)

    return OrchestratorWrapper()
