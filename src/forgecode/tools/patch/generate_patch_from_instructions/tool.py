# tools/patch/generate_patch_from_instructions/tool.py

"""Generate a unified diff patch from natural language instructions.

Strategy (format-agnostic + full-file fallback):
    1. Call the LLM with the standard prompt.
    2. Normalize the output (full file, unified diff, or fragment).
    3. If still a fragment, retry with reinforced prompt.
    4. If still a fragment, fall back to ``_generate_full_file``.

The implementation is split into small modules:
    - ``_validators``        : input validation, path resolution, file reading
    - ``_llm_calls``         : standard LLM call, full-file fallback
    - ``_normalization``     : normalization wrapper
    - ``_final_validation``  : reject tokens, syntax, empty
    - ``_generation``        : main generation flow (3 attempts)
    - ``_result``            : ``already_correct_result`` helper

This module is the orchestrator: it wires everything together.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.models.core.base import BaseLLM
from forgecode.tools.base_tool import Tool, ToolResult

from .tool_pkg import (
    already_correct_result,
    generate_code,
    read_file,
    resolve_path,
    validate_input,
)

from .correctness import is_code_already_correct
from .model_selector import get_best_model_from_context, get_model_name
from .result_builder import build_patch_result

logger = LoggerManager.get_logger(__name__)


class GeneratePatchFromInstructionsTool(Tool):
    """Generate a unified diff patch from natural language instructions."""

    name = "generate_patch_from_instructions"
    description = (
        "Generate a unified diff patch from natural language instructions."
    )

    def __init__(
        self,
        llm: BaseLLM | None = None,
        context: Any = None,
    ) -> None:
        """Initialize the tool.

        Args:
            llm: Optional LLM instance. If None, resolves from context.
            context: Tool context (sandbox, etc.).
        """
        super().__init__(context=context)

        if llm is not None:
            self.llm = llm
            logger.info("🔍 [GeneratePatch] Using provided LLM: %r", llm)
            return

        self.llm = get_best_model_from_context(context)

        if self.llm is None:
            logger.warning("⚠️ [GeneratePatch] No LLM available")
        else:
            logger.info(
                "🔍 [GeneratePatch] Using model: %s",
                get_model_name(self.llm),
            )

    async def run(
        self,
        path: str,
        instructions: str,
        language: str = "python",
        **kwargs: Any,
    ) -> ToolResult:
        """Generate a patch for ``path`` applying ``instructions``.

        Args:
            path: Relative path of the file to modify.
            instructions: Natural language instructions.
            language: Programming language (default: python).
            **kwargs: Extra arguments (ignored).

        Returns:
            ToolResult with the patch in metadata, or an error.
        """
        # 1. Validate input
        validation_error = validate_input(path, instructions)
        if validation_error is not None:
            return validation_error

        # 2. Resolve LLM
        llm = self.llm
        if llm is None:
            from .errors import error_result
            return error_result(
                "LLM is not configured for generate_patch_from_instructions."
            )

        # 3. Resolve path
        target_path = resolve_path(path, self.get_sandbox())
        if isinstance(target_path, ToolResult):
            return target_path

        # 4. Read file
        old_code = await read_file(target_path, path)
        if isinstance(old_code, ToolResult):
            return old_code

        # 5. Short-circuit: code already correct
        if is_code_already_correct(old_code, instructions):
            return already_correct_result(path, language, old_code)

        # 6. Generate new code (3-attempt fallback)
        new_code = await generate_code(
            llm=llm,
            path=path,
            old_code=old_code,
            instructions=instructions,
            language=language,
        )
        if isinstance(new_code, ToolResult):
            return new_code

        # 7. Build patch result
        return build_patch_result(
            path=path,
            language=language,
            old_code=old_code,
            new_code=new_code,
        )


__all__ = ["GeneratePatchFromInstructionsTool"]
