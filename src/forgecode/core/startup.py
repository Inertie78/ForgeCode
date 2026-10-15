# core/startup.py

from .prompt_validator import PromptValidator

def validate_prompts_or_exit():
    validator = PromptValidator()
    report = validator.validate_all()

    for file, result in report.items():
        if not result["ok"]:
            print(f"[PROMPT ERROR] {file}: {result['errors']}")
            raise SystemExit(1)
