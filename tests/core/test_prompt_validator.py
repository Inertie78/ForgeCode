# tests/core/test_prompt_validator.py

from forgecode.core.prompt_validator import PromptValidator
from pathlib import Path

def test_validate_file_ok(tmp_path):
    md = tmp_path / "test.md"
    md.write_text("[BLOCK]\nHello {{VAR}}")

    validator = PromptValidator(base_path=tmp_path)
    result = validator.validate_file("test.md")

    assert result["ok"] is True

def test_prompt_validator_missing():
    v = PromptValidator(base_path="prompts")
    result = v.validate_file("does_not_exist.md")
    assert result["ok"] is False

def test_prompt_validator_duplicate(tmp_path):
    md = tmp_path / "dup.md"
    md.write_text("[BLOCK]\nHello\n[BLOCK]\nAgain")
    v = PromptValidator(base_path=tmp_path)
    result = v.validate_file("dup.md")
    assert result["ok"] is False

def test_validate_duplicate_blocks(tmp_path):
    md = tmp_path / "dup.md"
    md.write_text("[BLOCK]\nHello\n[BLOCK]\nAgain")

    validator = PromptValidator(base_path=tmp_path)
    result = validator.validate_file("dup.md")

    assert result["ok"] is False
    assert "Duplicate" in result["errors"][0]
