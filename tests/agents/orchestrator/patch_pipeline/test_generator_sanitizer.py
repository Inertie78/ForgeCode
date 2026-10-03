# tests/agents/orchestrator/patch_pipeline/test_generator_sanitizer.py

from forgecode.agents.orchestrator.patch_pipeline.generator.sanitizer import (
    sanitize_patch,
)


class TestLanguageLineStripping:
    def test_strips_python_tag(self):
        patch = "python\n--- a.py\n+++ a.py\n"
        assert sanitize_patch(patch) == "--- a.py\n+++ a.py\n"

    def test_strips_diff_tag(self):
        patch = "diff\n--- a.py\n+++ a.py\n"
        assert sanitize_patch(patch) == "--- a.py\n+++ a.py\n"

    def test_keeps_real_diff_first_line(self):
        patch = "--- a.py\n+++ a.py\n@@\n-x\n+y\n"
        assert sanitize_patch(patch).startswith("--- a.py")


class TestFenceStripping:
    def test_strips_json_fence(self):
        patch = "```json\n--- a.py\n+++ a.py\n```"
        result = sanitize_patch(patch)
        assert "```" not in result
        assert "--- a.py" in result

    def test_strips_plain_fence(self):
        patch = "```\n--- a.py\n+++ a.py\n```"
        result = sanitize_patch(patch)
        assert "```" not in result
        assert "--- a.py" in result


class TestLeadingNewlines:
    def test_removes_leading_newlines(self):
        patch = "\n\n--- a.py\n+++ a.py\n"
        assert sanitize_patch(patch).startswith("--- a.py")


class TestEdgeCases:
    def test_empty_string(self):
        assert sanitize_patch("") == ""

    def test_none(self):
        assert sanitize_patch(None) == ""  # type: ignore[arg-type]

    def test_no_change(self):
        patch = "--- a.py\n+++ a.py\n"
        assert sanitize_patch(patch) == patch
