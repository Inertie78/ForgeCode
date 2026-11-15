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
# NOTE — torch / sentence_transformers
# ============================================================================
#
# Ce conftest.py ne stubbe PAS sentence_transformers, et ne trace PAS
# le chargement de torch.
#
# La séparation des tests lourds (torch ~500 MB) est assurée par :
#   1. Le conftest.py racine, via `_OPTIONAL_EXTRAS` : en CI, [dev] only
#      → sentence_transformers et torch absents → les fichiers de test
#      qui en dépendent sont sautés (find_spec retourne None).
#   2. Le code de production, qui importe torch et sentence_transformers
#      de façon paresseuse (dans les fonctions qui les utilisent, pas au
#      niveau module). Voir forgecode/models/core/hardware.py et
#      forgecode/core/context/ranking/sbert.py.
#   3. Les fichiers de test eux-mêmes, via pytest.importorskip() au
#      niveau module (test_embedding.py, test_context_ranking_sbert.py,
#      test_ollama_model.py, test_selector.py). C'est la solution la
#      plus fiable : le fichier entier est sauté si l'extra manque.
#
# Le GC périodique (anti-accumulation de mocks) est géré par
# pytest-gc-steward (--gc-every 10 dans addopts).
#
# Le skip des tests no_xdist (rlimit, fork, signaux) est géré par
# tests/sandbox/conftest.py, qui s'exécute dans chaque worker xdist.


# ============================================================================
# DUMMY LLM
# ============================================================================


class DummyLLM(BaseLLM):
    """LLM minimal utilisé pour les tests AST."""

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
        self, request: CompletionRequest,
    ) -> CompletionResponse:
        messages = getattr(request, "messages", []) or []
        prompt = "\n".join(
            str(message.get("content", ""))
            for message in messages
            if isinstance(message, dict)
        )
        if "Last execution result:" in prompt:
            return CompletionResponse(
                text="""
                {"fix_required": true, "fix_applied": true,
                 "suggested_fix": "Retry the AST rename after rollback."}
                """
            )
        return CompletionResponse(
            text=f"""
            {{"goal": "rename foo to bar",
              "steps": [{{"type": "ast_edit", "path": "{self.file_path}",
                "language": "python", "operation": "rename_symbol",
                "target": {{"symbol": "foo", "new_name": "bar"}}}}]}}
            """
        )

    async def stream_completion(self, request):
        yield ""

    async def embed(self, request: EmbeddingsRequest) -> EmbeddingsResponse:
        return EmbeddingsResponse(embeddings=[[0.0]], raw=None)


# ============================================================================
# FIXTURES PARTAGÉES
# ============================================================================


@pytest.fixture
def ctx(tmp_path):
    return AgentContext(
        user_input="test", history=[],
        workspace_root=str(tmp_path), metadata={},
    )


@pytest.fixture
def tool_registry(ctx):
    return ToolRegistry(context=ctx)


@pytest.fixture
def orch(tool_registry, ctx, tmp_path, monkeypatch):
    file_path = tmp_path / "sample.py"
    orchestrator = AgentOrchestrator(
        llm=DummyLLM(str(file_path)),
        tools=tool_registry,
        workspace_root=ctx.workspace_root,
    )

    async def fake_review_step(*args, **kwargs):
        return None

    monkeypatch.setattr(
        "forgecode.agents.orchestrator.step_dispatcher.handle_review_step",
        fake_review_step,
    )

    class OrchestratorWrapper:
        async def handle(self, context):
            return await orchestrator.handle_with_meta(context)

    return OrchestratorWrapper()
