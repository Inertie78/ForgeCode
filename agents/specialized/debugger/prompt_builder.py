# agents/specialized/debugger/prompt_builder.py

from __future__ import annotations

import json
from typing import Any


_SYSTEM_INSTRUCTIONS = (
    "Based on the error above, provide a fix.\n"
    "IMPORTANT:\n"
    "Return ONLY one valid JSON object.\n"
    "Do not use Markdown.\n"
    "Do not use a code fence.\n"
    "Do not include text before the JSON.\n"
    "Do not include text after the JSON.\n"
    "Do not include chat template tokens.\n"
    'Format: {"fix_required": true/false, "fix_applied": true/false, '
    '"suggested_fix": "description of the fix"}\n'
    'If you cannot fix the error, set fix_required=False and suggested_fix="".\n'
)


def build_user_prompt(
    user_input: Any,
    last_result: Any,
    verdict: dict[str, Any],
) -> str:
    """
    Construit le prompt utilisateur à partir du contexte.
    """
    verdict_json = json.dumps(
        verdict,
        indent=2,
        ensure_ascii=False,
        default=str,
    )

    return (
        f"User request:\n"
        f"{user_input}\n\n"
        f"Last execution result:\n"
        f"{last_result}\n\n"
        f"Reviewer verdict:\n"
        f"{verdict_json}\n\n"
        f"{_SYSTEM_INSTRUCTIONS}"
    )
