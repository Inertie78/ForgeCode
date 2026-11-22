# tests/core/planning/_fake_llm.py

"""Local fake LLM for planning tests.

Self-contained copy of the ``OrchFakeLLM`` pattern from
``tests/e2e/_fake_llm.py``. Kept local to avoid coupling the
planning tests to the E2E suite.

Contract notes:
    - ``complete()`` returns a canned ``CompletionResponse``.
    - ``prompts`` records the raw user message of each call, so
      tests can assert on prompt content.
    - ``stream_completion`` and ``embed`` are not used by the
      planner and raise ``NotImplementedError``.
"""

from __future__ import annotations

from typing import AsyncIterator

from forgecode.models.core.base import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
    LLMConfig,
)


class PlanningFakeLLM(BaseLLM):
    """Fake LLM returning a single predefined response."""

    def __init__(self, response: str) -> None:
        super().__init__(LLMConfig(model_name="fake-planning"))
        self.response = response
        self.prompts: list[str] = []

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

    async def embed(
        self, request: EmbeddingsRequest
    ) -> EmbeddingsResponse:
        raise NotImplementedError(
            "PlanningFakeLLM.embed is not used by the planner"
        )

    @staticmethod
    def _extract_user(request: CompletionRequest) -> str:
        for msg in request.messages:
            if msg.get("role") == "user":
                return msg.get("content", "")
        return ""


__all__ = ["PlanningFakeLLM"]
