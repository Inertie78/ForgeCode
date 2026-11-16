# tests/e2e/_fake_llm.py

"""Local fake LLM for E2E scenarios.

Self-contained copy of the benchmark fake LLM. Kept local to
avoid coupling E2E tests to ``tests/benchmarks/orchestrator``.

Contract notes:
    - The reviewer response uses the CORRECT format
      (``{"approve": bool, "issues": [...]}``) expected by
      ``execution_result.handle_review``.
    - All plan steps use the REAL keys consumed by
      ``handlers/edit/tools/*.py`` (e.g. ``new_content``,
      ``force_overwrite``), not the naive ``content`` key.
"""

from __future__ import annotations

from typing import Any, AsyncIterator

from forgecode.models.core import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
    LLMConfig,
)


# ---------------------------------------------------------------------------
# PLAN RESPONSES
# ---------------------------------------------------------------------------

PLANNER_PLAN_WRITE_OVERWRITE = """
{
  "steps": [
    {
      "type": "edit",
      "tool": "write_file",
      "path": "sample.py",
      "new_content": "def bar():\\n    return 2\\n",
      "force_overwrite": true
    },
    {
      "type": "finish",
      "tool": "finish"
    }
  ]
}
""".strip()


PLANNER_PLAN_AST_RENAME = """
{
  "steps": [
    {
      "type": "ast_edit",
      "path": "sample.py",
      "language": "python",
      "operation": "rename_symbol",
      "target": {
        "symbol": "foo",
        "new_name": "bar"
      }
    },
    {
      "type": "finish",
      "tool": "finish"
    }
  ]
}
""".strip()


# Two-step plan that proves the snapshot/rollback machinery is wired:
#
#   Step 1: write_file with force_overwrite=True -> succeeds,
#           sample.py now contains "def bar()".
#
#   Step 2: edit with an unknown tool -> dispatch_edit returns
#           {"success": False, "error_type": "unknown_tool"},
#           edit_has_failed returns True, handle_edit_failure
#           runs rollback_workspace(snapshot), restoring sample.py.
#
# The final assertion "def foo in content and def bar not in content"
# would ONLY be true if the rollback actually restored the file.
#
# NOTE: write_file_nonexistent is intentionally NOT in
# ``read_injection._EDIT_TOOLS`` so no read_file step is injected
# before it. That keeps the failure path minimal and deterministic.
PLANNER_PLAN_ROLLBACK_AFTER_PARTIAL_SUCCESS = """
{
  "steps": [
    {
      "type": "edit",
      "tool": "write_file",
      "path": "sample.py",
      "new_content": "def bar():\\n    return 2\\n",
      "force_overwrite": true
    },
    {
      "type": "ast_edit",
      "path": "missing_after_write.py",
      "language": "python",
      "operation": "rename_symbol",
      "target": {
        "symbol": "foo",
        "new_name": "bar"
      }
    },
    {
      "type": "finish",
      "tool": "finish"
    }
  ]
}
""".strip()


# ---------------------------------------------------------------------------
# REVIEWER RESPONSES
# ---------------------------------------------------------------------------

REVIEWER_APPROVE = '{"approve": true, "issues": []}'
REVIEWER_REJECT = (
    '{"approve": false, "issues": ["missing docstring"]}'
)


# ---------------------------------------------------------------------------
# DEFAULT RESPONSES
# ---------------------------------------------------------------------------

CODING_SIMPLE = "def hello():\n    return 'world'\n"
FINISH_DONE = "done"


DEBUGGER_FIX_REQUIRED = '''
{
  "valid": true,
  "fix_required": true,
  "fix_applied": false,
  "suggested_fix": "Add a docstring to bar()",
  "debugger_available": true
}
'''.strip()


DEFAULT_RESPONSES: dict[str, str] = {
    "planner": PLANNER_PLAN_AST_RENAME,
    "coding": CODING_SIMPLE,
    "debugger": DEBUGGER_FIX_REQUIRED,
    "reviewer": REVIEWER_APPROVE,
}


# ---------------------------------------------------------------------------
# FAKE LLM
# ---------------------------------------------------------------------------


class OrchFakeLLM(BaseLLM):
    """Fake LLM returning a predefined response per role."""

    def __init__(self, role: str, response: str) -> None:
        super().__init__(LLMConfig(model_name=f"fake-{role}"))
        self.role = role
        self.response = response
        self.prompts: list[str] = []

    async def embed(
        self, request: EmbeddingsRequest
    ) -> EmbeddingsResponse:
        """Not used in E2E scenarios."""
        raise NotImplementedError(
            "OrchFakeLLM.embed is not used in E2E tests"
        )

    async def complete(
        self, request: CompletionRequest
    ) -> CompletionResponse:
        self.prompts.append(self._extract_user(request))
        return CompletionResponse(text=self.response)

    async def stream_completion(
        self, request: CompletionRequest
    ) -> AsyncIterator[str]:
        resp = await self.complete(request)
        yield resp.text

    @staticmethod
    def _extract_user(request: CompletionRequest) -> str:
        for msg in request.messages:
            if msg.get("role") == "user":
                return msg.get("content", "")
        return ""


class FakeModelManager:
    """Fake ModelManager returning one ``OrchFakeLLM`` per role."""

    def __init__(self, responses_by_role: dict[str, str]) -> None:
        self._responses = dict(responses_by_role)
        self._cache: dict[str, OrchFakeLLM] = {}

    def set_response(self, role: str, response: str) -> None:
        """Update the response for a role (clears cache)."""
        self._responses[role] = response
        self._cache.pop(role, None)

    def get_current(self) -> str:
        return "fake-current"

    def get_config_for_role(self, role: str) -> LLMConfig:
        return LLMConfig(model_name=f"fake-{role}")

    def get_by_role(self, role: str) -> OrchFakeLLM:
        if role not in self._cache:
            response = self._responses.get(role, "")
            self._cache[role] = OrchFakeLLM(role, response)
        return self._cache[role]

    def get(self, name: str) -> Any:
        return None

    def get_llm(self, role: str) -> OrchFakeLLM:
        return self.get_by_role(role)


__all__ = [
    "CODING_SIMPLE",
    "DEFAULT_RESPONSES",
    "DEBUGGER_FIX_REQUIRED",
    "FakeModelManager",
    "FINISH_DONE",
    "OrchFakeLLM",
    "PLANNER_PLAN_AST_RENAME",
    "PLANNER_PLAN_ROLLBACK_AFTER_PARTIAL_SUCCESS",
    "PLANNER_PLAN_WRITE_OVERWRITE",
    "REVIEWER_APPROVE",
    "REVIEWER_REJECT",
]
