# tests/agents/test_reviewer_strict.py

import pytest
from forgecode.agents.specialized.reviewer_strict import ReviewerStrictAgent
from forgecode.agents.core.base_agent import AgentContext
from forgecode.models.core.base import BaseLLM
from forgecode.models.core.base import LLMConfig  # <- importe la vraie config LLM


class DummyLLM(BaseLLM):
    def __init__(self):
        # Config minimale valide pour satisfaire le typage
        cfg = LLMConfig(
            model_name="dummy",
            temperature=0.0,
            max_tokens=256,
        )
        super().__init__(config=cfg)

    def build_request(self, **k):
        return k

    async def complete(self, req):
        return type(
            "R",
            (),
            {
                "text": (
                    "Thought: ok\n"
                    "Action: finish\n"
                    "ActionInput: "
                    "{\"output\": \"{\\\"score\\\": 90, \\\"verdict\\\": \\\"accept\\\"}\"}"
                )
            },
        )

    async def stream_completion(self, req):
        # Flux minimal : un seul élément, identique à complete
        yield await self.complete(req)

    async def embed(self, texts):
        # Stub : vecteurs nuls
        return [[0.0] * 1 for _ in texts]


class DummyTool:
    name = "noop"
    description = "noop"
    async def run(self, **k):
        return None


@pytest.mark.asyncio
async def test_reviewer_strict_json():
    agent = ReviewerStrictAgent(
        llm=DummyLLM(),
        tools={"noop": DummyTool()},
        memory=None,
    )
    ctx = AgentContext("test", [], ".", {})
    result = await agent.run(ctx)
    assert result["score"] == 90
    assert result["verdict"] == "accept"
