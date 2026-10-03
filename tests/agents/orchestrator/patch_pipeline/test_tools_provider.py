# tests/agents/orchestrator/patch_pipeline/test_tools_provider.py

from forgecode.agents.orchestrator.patch_pipeline import meta as meta_utils
from forgecode.agents.orchestrator.patch_pipeline.constants import (
    APPLY_TOOL_NAME,
    GENERATE_TOOL_NAME,
)
from forgecode.agents.orchestrator.patch_pipeline.tools_provider import get_tools


class TestGetTools:
    def test_both_present(self):
        gen = object()
        apply_ = object()
        tools = {GENERATE_TOOL_NAME: gen, APPLY_TOOL_NAME: apply_}
        meta = meta_utils.new_meta()

        result_gen, result_apply = get_tools(tools, meta)
        assert result_gen is gen
        assert result_apply is apply_
        assert meta["timeline"] == []

    def test_missing_generate(self):
        apply_ = object()
        tools = {APPLY_TOOL_NAME: apply_}
        meta = meta_utils.new_meta()

        result_gen, result_apply = get_tools(tools, meta)
        assert result_gen is None
        assert result_apply is None
        assert any("generate_patch" in entry for entry in meta["timeline"])

    def test_missing_apply(self):
        gen = object()
        tools = {GENERATE_TOOL_NAME: gen}
        meta = meta_utils.new_meta()

        result_gen, result_apply = get_tools(tools, meta)
        assert result_gen is None
        assert result_apply is None
        assert any("apply_patch" in entry for entry in meta["timeline"])

    def test_both_missing(self):
        meta = meta_utils.new_meta()
        result_gen, result_apply = get_tools({}, meta)
        assert result_gen is None
        assert result_apply is None
        assert len(meta["timeline"]) == 2
