# tools/patch/generate_patch_from_instructions/tool_pkg/_final_validation.py

"""Final validation of generated code.

Responsibilities:
    - Reject forbidden tokens (LLM artifacts).
    - Reject empty content.
    - Reject syntactically invalid Python.
    - Ensure a trailing newline (pylint C0304).

The trailing newline is added LAST, after all validations, so
that invalid code is rejected before any modification.
"""

from __future__ import annotations

import ast

from forgecode.tools.base_tool import ToolResult

from ..constants import REJECT_TOKENS
from ..errors import error_result


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _ensure_final_newline(code: str) -> str:
    """Ensure ``code`` ends with a newline (pylint C0304).

    Many linters (pylint, flake8) require source files to end with
    a single newline. LLMs sometimes omit it. This helper adds it
    when missing, without changing the code semantics.

    Args:
        code: Source code (possibly empty).

    Returns:
        Code ending with a single newline (added if missing).
    """
    if not code:
        return code
    if code.endswith("\n"):
        return code
    return code + "\n"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------


def validate_and_return(
    new_code: str,
    language: str,
    path: str,
) -> str | ToolResult:
    """Validate the final new_code (reject tokens, syntax, empty).

    Validation order:
        1. Forbidden tokens (LLM artifacts).
        2. Empty content.
        3. Syntax (Python only).
        4. Final newline (pylint C0304) — added last.

    Args:
        new_code: Generated code.
        language: Programming language (e.g. "python").
        path: File path (for error messages).

    Returns:
        Validated code (str), or ToolResult error.
    """
    # 1. Forbidden tokens
    for token in REJECT_TOKENS:
        if token in new_code:
            return error_result(
                f"LLM response contains invalid token '{token}'."
            )

    # 2. Empty content
    if not new_code.strip():
        return error_result(
            "LLM returned empty file content after normalization."
        )

    # 3. Syntax validation (Python only)
    if language == "python":
        try:
            ast.parse(new_code)
        except SyntaxError as exc:
            return error_result(
                "LLM response is not valid Python: "
                f"{exc.msg} (line {exc.lineno})",
                metadata={"path": path},
            )

    # 4. Ensure final newline (pylint C0304)
    new_code = _ensure_final_newline(new_code)

    return new_code


__all__ = ["validate_and_return"]
