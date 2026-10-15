# tests/cli/test_all_prompts.py

from forgecode.core.prompt_validator import PromptValidator

def test_all_prompts_valid():
    v = PromptValidator()
    report = v.validate_all()
    for file, result in report.items():
        assert result["ok"], f"Invalid prompt: {file} → {result['errors']}"
