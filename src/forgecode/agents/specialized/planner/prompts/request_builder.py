# agents/specialized/planner/prompts/request_builder.py

"""
Construction de la requête LLM.

Responsabilité unique : assembler une CompletionRequest
à partir du prompt système et du prompt utilisateur.
"""

from __future__ import annotations

from typing import Any

from forgecode.models.core.base import CompletionRequest


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def build_request(
    system_prompt: str,
    user_prompt: str,
    llm_config: Any,
) -> CompletionRequest:
    """
    Construit la requête envoyée au LLM.

    Args:
        system_prompt: Prompt système du planner
        user_prompt: Prompt utilisateur
        llm_config: Configuration du LLM

    Returns:
        CompletionRequest configurée
    """
    return CompletionRequest(
        system_prompt=system_prompt,
        messages=[
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        config=llm_config,
    )
