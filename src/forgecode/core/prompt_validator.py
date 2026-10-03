# core/prompt_validator.py
import re
from pathlib import Path

from typing import Dict, Any

class PromptValidator:
    """
    Vérifie la cohérence et la validité des prompts Markdown.
    - Variables {{VAR}}
    - Blocs [KEY]
    - Fichiers manquants
    """

    VAR_PATTERN = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
    BLOCK_PATTERN = re.compile(r"\[([A-Z0-9_]+)\]")

    def __init__(self, base_path="prompts"):
        self.base_path = Path(base_path)

    def validate_file(self, filename: str) -> Dict[str, Any]:
        path = self.base_path / filename
        if not path.exists():
            return {"ok": False, "error": f"Missing file: {filename}"}

        content = path.read_text(encoding="utf-8")

        vars_found = self.VAR_PATTERN.findall(content)
        blocks_found = self.BLOCK_PATTERN.findall(content)

        errors = []

        # Vérifier doublons
        if len(blocks_found) != len(set(blocks_found)):
            errors.append("Duplicate [KEY] blocks detected")

        # Vérifier variables orphelines
        for var in vars_found:
            if f"{{{{{var}}}}}" not in content:
                errors.append(f"Variable placeholder malformed: {var}")

        return {
            "ok": len(errors) == 0,
            "errors": errors,
            "vars": vars_found,
            "blocks": blocks_found,
        }

    def validate_all(self):
        results = {}
        for md in self.base_path.rglob("*.md"):
            rel = md.relative_to(self.base_path)
            results[str(rel)] = self.validate_file(str(rel))
        return results
