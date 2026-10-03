# tests/agents/orchestrator/patch_pipeline/test_review.py

from dataclasses import dataclass, field

import pytest

from forgecode.agents.orchestrator.patch_pipeline import meta as meta_utils
from forgecode.agents.orchestrator.patch_pipeline.review import (
    is_patch_accepted,
    run_review,
)

from .conftest import FakeReviewer


@dataclass
class FakeCtx:
    metadata: dict = field(default_factory=dict)


@pytest.mark.asyncio
class TestRunReview:
    async def test_success(self):
        reviewer = FakeReviewer(review={"score": 90, "verdict": "accept"})
        ctx = FakeCtx()
        meta = meta_utils.new_meta()

        result = await run_review(reviewer, ctx, meta)
        assert result == {"score": 90, "verdict": "accept"}
        assert "ReviewStrict executed" in meta["timeline"]
        assert ctx.metadata["last_tool"] == "apply_patch"

    async def test_exception(self):
        reviewer = FakeReviewer(exception=RuntimeError("crash"))
        ctx = FakeCtx()
        meta = meta_utils.new_meta()

        result = await run_review(reviewer, ctx, meta)
        assert result is None
        assert "ReviewStrict error" in meta["timeline"]


class TestIsPatchAccepted:
    def test_approve_true(self):
        assert is_patch_accepted({"approve": True}) is True

    def test_score_and_verdict_accept(self):
        assert is_patch_accepted({
            "score": 90,
            "verdict": "accept",
        }) is True

    def test_score_below_threshold(self):
        assert is_patch_accepted({
            "score": 50,
            "verdict": "accept",
        }) is False

    def test_verdict_reject(self):
        assert is_patch_accepted({
            "score": 90,
            "verdict": "reject",
        }) is False

    def test_custom_threshold(self):
        assert is_patch_accepted(
            {"score": 60, "verdict": "accept"},
            min_score=50,
        ) is True

    def test_non_dict(self):
        assert is_patch_accepted("not a dict") is False

    def test_empty_dict(self):
        assert is_patch_accepted({}) is False

    def test_string_score(self):
        assert is_patch_accepted({
            "score": "90",
            "verdict": "accept",
        }) is True

    def test_invalid_score(self):
        assert is_patch_accepted({
            "score": "abc",
            "verdict": "accept",
        }) is False
