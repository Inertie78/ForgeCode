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


# ============================================================================
# OPTIONAL EXTRAS — skip tests that need modules not installed
# ============================================================================
#
# Some tests (models backends, benchmarks) require optional extras
# ([ollama], [llama-cpp], [gpu], [semantic]). CI installs only [dev],
# so those modules are missing and pytest fails at collection time.
#
# This hook skips the affected test modules *dynamically* by checking
# which optional modules are actually importable. It does NOT modify
# the tests themselves, and it does NOT trigger on local dev machines
# where all extras are installed.
#
# Opt-in: set FORGECODE_REQUIRE_ALL_EXTRAS=1 to force full collection
# (e.g. to verify that all extras are installed).

import importlib.util
import os
from pathlib import Path


_OPTIONAL_EXTRAS: tuple[str, ...] = (
    "ollama",
    "llama_cpp",
    "torch",
    "sentence_transformers",
    "pynvml",
    "chromadb",
)

_REQUIRE_ALL = os.environ.get(
    "FORGECODE_REQUIRE_ALL_EXTRAS", "0"
) == "1"


def _missing_extras() -> set[str]:
    """Return the set of optional modules that are NOT importable."""
    if _REQUIRE_ALL:
        return set()
    return {
        name
        for name in _OPTIONAL_EXTRAS
        if importlib.util.find_spec(name) is None
    }


def _module_imports_missing(source: Path, missing: set[str]) -> bool:
    """Return True if ``source`` imports any of the missing modules."""
    try:
        head = source.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    for mod in missing:
        # Match ``import mod``, ``from mod import``, ``from mod.x import``
        if (
            f"import {mod}" in head
            or f"from {mod} " in head
            or f"from {mod}." in head
        ):
            return True
    return False


def pytest_collection_modifyitems(config, items):
    """Skip tests that import optional modules not installed."""
    missing = _missing_extras()
    if not missing:
        return

    reason = f"optional extras not installed: {sorted(missing)}"
    skip_marker = pytest.mark.skip(reason=reason)

    for item in items:
        source = Path(str(item.fspath))
        if source.is_file() and _module_imports_missing(source, missing):
            item.add_marker(skip_marker)
