# agents/specialized/reviewer/prompt_builder.py

from __future__ import annotations

from typing import Any


_SYSTEM_INSTRUCTIONS = (
    "IMPORTANT: You MUST answer ONLY with a strict JSON object.\n"
    "No text before or after the JSON.\n"
    'Format: {"approve": true/false, "issues": ["issue1", "issue2"]}\n'
)


def build_user_prompt(
    step_type: str,
    tool_name: str,
    user_input: Any,
    review_content: str,
) -> str:
    """Construit le prompt utilisateur pour la review LLM."""
    return (
        f"Step type: {step_type}\n"
        f"Tool used: {tool_name}\n\n"
        f"User request:\n{user_input}\n\n"
        f"Content to review:\n{review_content}\n\n"
        f"{_SYSTEM_INSTRUCTIONS}"
    )


def truncate_content(content: str, max_length: int) -> str:
    """Tronque le contenu si nécessaire, avec un marqueur explicite."""
    if len(content) <= max_length:
        return content
    return content[:max_length] + "\n... (content truncated)"
