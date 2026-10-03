# tests/agents/orchestrator/patch_pipeline/test_generator_extractor.py

from dataclasses import dataclass, field
from typing import Any

from forgecode.agents.orchestrator.patch_pipeline.generator.extractor import (
    extract_patch_and_hashes,
    validate_generation_result,
)


@dataclass
class FakeGenResult:
    success: bool = True
    output: Any = None
    error: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)


class TestExtractFromObject:
    def test_from_metadata(self):
        gen = FakeGenResult(
            metadata={
                "patch": "--- a\n+++ a\n",
                "source_hash": "sha_src",
                "target_hash": "sha_tgt",
            }
        )
        patch, src, tgt = extract_patch_and_hashes(gen)
        assert patch == "--- a\n+++ a\n"
        assert src == "sha_src"
        assert tgt == "sha_tgt"

    def test_from_output_string(self):
        gen = FakeGenResult(output="--- a\n+++ a\n")
        patch, src, tgt = extract_patch_and_hashes(gen)
        assert patch == "--- a\n+++ a\n"
        assert src is None
        assert tgt is None

    def test_metadata_takes_priority_over_output(self):
        gen = FakeGenResult(
            metadata={"patch": "from_metadata"},
            output="from_output",
        )
        patch, _, _ = extract_patch_and_hashes(gen)
        assert patch == "from_metadata"


class TestExtractFromDict:
    def test_direct_dict(self):
        gen = {
            "patch": "p",
            "source_hash": "s",
            "target_hash": "t",
        }
        patch, src, tgt = extract_patch_and_hashes(gen)
        assert patch == "p"
        assert src == "s"
        assert tgt == "t"

    def test_nested_metadata(self):
        gen = {
            "metadata": {
                "patch": "p",
                "source_hash": "s",
                "target_hash": "t",
            }
        }
        patch, src, tgt = extract_patch_and_hashes(gen)
        assert patch == "p"
        assert src == "s"
        assert tgt == "t"

    def test_output_fallback(self):
        gen = {"output": "p"}
        patch, _, _ = extract_patch_and_hashes(gen)
        assert patch == "p"

    def test_empty_dict(self):
        patch, src, tgt = extract_patch_and_hashes({})
        assert patch is None
        assert src is None
        assert tgt is None


class TestValidateGenerationResult:
    def test_success_true(self):
        gen = FakeGenResult(success=True)
        assert validate_generation_result(gen) is None

    def test_success_false_with_error(self):
        gen = FakeGenResult(success=False, error="boom")
        assert validate_generation_result(gen) == "boom"

    def test_success_false_without_error(self):
        gen = FakeGenResult(success=False, error=None)
        assert validate_generation_result(gen) == "Patch generation tool failed"

    def test_no_success_attribute(self):
        # objet sans attribut success
        class Plain:
            pass
        assert validate_generation_result(Plain()) is None
