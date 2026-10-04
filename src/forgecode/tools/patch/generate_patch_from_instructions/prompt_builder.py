# tools/patch/generate_patch_from_instructions/prompt_builder.py

from __future__ import annotations


_SYSTEM_TEMPLATE = (
    "You are an expert code refactoring assistant.\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "YOUR TASK\n"
    "═══════════════════════════════════════════════════════════════\n"
    "You receive a COMPLETE source file and modification instructions.\n"
    "You MUST return the COMPLETE new file with the modification applied.\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "CRITICAL RULES — READ CAREFULLY\n"
    "═══════════════════════════════════════════════════════════════\n"
    "1. Return the FULL FILE, not just the modified part.\n"
    "2. PRESERVE all existing code (imports, functions, classes, methods)\n"
    "   that is not modified by the instructions.\n"
    "3. If you add a method to a class, return the WHOLE class with\n"
    "   BOTH the existing methods AND the new method.\n"
    "4. Do NOT return a diff, a patch, or a fragment.\n"
    "5. Do NOT wrap the output in Markdown fences (```).\n"
    "6. Do NOT add explanations, comments, or extra text.\n"
    "7. The output MUST be a valid, complete {language} module.\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "EXAMPLE\n"
    "═══════════════════════════════════════════════════════════════\n"
    "Given this file:\n"
    "\n"
    "class Calculator:\n"
    "    def add(self, a: int, b: int) -> int:\n"
    "        return a + b\n"
    "\n"
    "And this instruction: 'Add a method multiply(self, a, b)'\n"
    "\n"
    "You MUST return:\n"
    "\n"
    "class Calculator:\n"
    "    def add(self, a: int, b: int) -> int:\n"
    "        return a + b\n"
    "    \n"
    "    def multiply(self, a: int, b: int) -> int:\n"
    "        return a * b\n"
    "\n"
    "You must NOT return only:\n"
    "\n"
    "    def multiply(self, a: int, b: int) -> int:\n"
    "        return a * b\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "BEFORE RESPONDING, VERIFY\n"
    "═══════════════════════════════════════════════════════════════\n"
    "☐ Does my output contain ALL the original code (unchanged parts)?\n"
    "☐ Does my output contain the requested modification?\n"
    "☐ Is my output a complete {language} module (not a fragment)?\n"
    "☐ Does my output have NO Markdown fences and NO explanations?\n"
    "\n"
    "If any answer is NO, rewrite your output before responding.\n"
    "\n"
    "Language: {language}"
)


_USER_TEMPLATE = (
    "═══════════════════════════════════════════════════════════════\n"
    "COMPLETE FILE TO MODIFY (preserve all unchanged parts):\n"
    "═══════════════════════════════════════════════════════════════\n"
    "Path: {path}\n"
    "\n"
    "{old_code}\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "INSTRUCTIONS\n"
    "═══════════════════════════════════════════════════════════════\n"
    "{instructions}\n"
    "\n"
    "═══════════════════════════════════════════════════════════════\n"
    "NOW RETURN THE COMPLETE FILE\n"
    "═══════════════════════════════════════════════════════════════\n"
    "Remember: return the ENTIRE file (all original code + modification).\n"
    "Do NOT return only the modified part.\n"
    "No Markdown fences (```). No explanations. No extra text."
)


def build_system_prompt(language: str) -> str:
    """Construit le system prompt pour la génération de patch."""
    return _SYSTEM_TEMPLATE.format(language=language)


def build_user_prompt(
    path: str,
    old_code: str,
    instructions: str,
    language: str,
) -> str:
    """Construit le user prompt pour la génération de patch."""
    return _USER_TEMPLATE.format(
        path=path,
        old_code=old_code,
        instructions=instructions,
        language=language,
    )
