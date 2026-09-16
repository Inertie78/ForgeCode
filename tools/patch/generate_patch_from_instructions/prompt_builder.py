# tools/patch/generate_patch_from_instructions/prompt_builder.py

from __future__ import annotations


_SYSTEM_TEMPLATE = (
    "You are an expert code refactoring assistant.\n"
    "You receive a complete file and modification instructions.\n"
    "You MUST return ONLY the complete new file content.\n"
    "No explanations, no comments around the code, no Markdown, no JSON, no tokens.\n"
    "Return EXACTLY the final code, ready to be written to the file.\n"
    "Language: {language}"
)


_USER_TEMPLATE = (
    "File: {path}\n\n"
    "Current code:\n"
    "```{language}\n"
    "{old_code}\n"
    "```\n\n"
    "Instructions:\n"
    "{instructions}\n\n"
    "Return ONLY the complete new file content. "
    "No explanations, no extra text, no tokens, no JSON, no Markdown."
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
