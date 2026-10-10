# tools/patch/generate_patch_from_instructions/tool.py

from __future__ import annotations

import ast
import hashlib
import aiofiles

from forgecode.core.logger import LoggerManager
from pathlib import Path
from typing import Any

from forgecode.models.core.base import BaseLLM
from forgecode.tools.base_tool import Tool, ToolResult

from .constants import REJECT_TOKENS
from .correctness import is_code_already_correct
from .errors import error_result
from .llm_output_cleaner import clean_llm_output, looks_like_fragment
from .model_selector import (
    get_best_model_from_context,
    get_model_name,
)
from .prompt_builder import build_system_prompt, build_user_prompt
from .result_builder import build_patch_result

logger = LoggerManager.get_logger(__name__)


class GeneratePatchFromInstructionsTool(Tool):
    name = "generate_patch_from_instructions"

    description = (
        "Generate a unified diff patch from natural language instructions."
    )

    def __init__(
        self,
        llm: BaseLLM | None = None,
        context=None,
    ) -> None:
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

    # ================================================================
    # API PUBLIQUE
    # ================================================================

    async def run(
        self,
        path: str,
        instructions: str,
        language: str = "python",
        **kwargs: Any,
    ) -> ToolResult:
        validation_error = self._validate_input(path=path, instructions=instructions)
        if validation_error is not None:
            return validation_error

        # Narrowing de self.llm pour Pylance :
        # _validate_input a déjà vérifié self.llm is not None,
        # mais le type-checker ne le sait pas.
        llm = self.llm
        if llm is None:
            return error_result(
                "LLM is not configured for generate_patch_from_instructions."
            )

        target_path = self._resolve_path(path)
        if isinstance(target_path, ToolResult):
            return target_path

        old_code = await self._read_file(target_path=target_path, path=path)
        if isinstance(old_code, ToolResult):
            return old_code

        # Court-circuit : code déjà correct
        if is_code_already_correct(old_code, instructions):
            return self._already_correct_result(path, language, old_code)

        new_code = await self._generate_code(
            llm=llm,
            path=path,
            old_code=old_code,
            instructions=instructions,
            language=language,
        )
        if isinstance(new_code, ToolResult):
            return new_code

        return build_patch_result(
            path=path,
            language=language,
            old_code=old_code,
            new_code=new_code,
        )

    # ================================================================
    # VALIDATION
    # ================================================================

    def _validate_input(self, path: str, instructions: str) -> ToolResult | None:
        # NOTE : la vérification de self.llm est faite dans run().
        if not path or not path.strip():
            return error_result("Path cannot be empty.")
        if not instructions or not instructions.strip():
            return error_result("Instructions cannot be empty.")
        return None

    # ================================================================
    # PATH
    # ================================================================

    def _resolve_path(self, path: str) -> str | ToolResult:
        if not isinstance(path, str) or not path.strip():
            return error_result(
                "Path cannot be empty.",
                metadata={"path": path},
            )

        sandbox = self.get_sandbox()
        if sandbox is None:
            return error_result(
                "generate_patch_from_instructions: sandbox is not initialized.",
                metadata={"path": path},
            )

        try:
            resolved = sandbox.resolve(path)
        except Exception as exc:
            return error_result(
                f"Invalid sandbox path: {exc}",
                metadata={"path": path},
            )

        try:
            resolved_path = Path(resolved).resolve()
            sandbox_root = Path(sandbox.root).resolve()
            resolved_path.relative_to(sandbox_root)
        except (OSError, ValueError, AttributeError) as exc:
            return error_result(
                f"Path escapes sandbox: {exc}",
                metadata={"path": path},
            )

        return str(resolved_path)

    # ================================================================
    # FILE
    # ================================================================

    @staticmethod
    async def _read_file(target_path: str, path: str) -> str | ToolResult:
        try:
            target = Path(target_path)

            if not target.exists():
                return error_result(
                    f"File not found: {path}",
                    metadata={"path": path},
                )

            if not target.is_file():
                return error_result(
                    f"Path is not a file: {path}",
                    metadata={"path": path},
                )

            async with aiofiles.open(target, "r", encoding="utf-8") as file:
                return await file.read()

        except UnicodeDecodeError as exc:
            return error_result(
                f"File is not valid UTF-8: {exc}",
                metadata={"path": path},
            )
        except OSError as exc:
            return error_result(
                f"Failed to read file: {exc}",
                metadata={"path": path},
            )

    # ================================================================
    # LLM
    # ================================================================

    async def _generate_code(
        self,
        llm: BaseLLM,
        path: str,
        old_code: str,
        instructions: str,
        language: str,
    ) -> str | ToolResult:
        system_prompt = build_system_prompt(language)
        user_prompt = build_user_prompt(
            path=path,
            old_code=old_code,
            instructions=instructions,
            language=language,
        )

        try:
            request = llm.build_request(
                system_prompt=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                tools=None,
                tool_choice=None,
            )
            response = await llm.complete(request)
        except Exception as exc:
            return error_result(f"LLM error: {exc}")

        if response is None:
            return error_result("LLM returned no response.")

        response_text = getattr(response, "text", None)
        if not isinstance(response_text, str):
            return error_result(
                "LLM response does not contain valid text."
            )

        new_code = clean_llm_output(response_text)

        # Garde-fou : détecter les fragments (LLM qui ne suit pas le prompt)
        if looks_like_fragment(new_code, old_code, instructions):
            logger.warning(
                "⚠️ [GeneratePatch] LLM produced a fragment instead of "
                "the complete file. new_code=%d chars, old_code=%d chars",
                len(new_code), len(old_code),
            )
            return error_result(
                "LLM produced a fragment instead of the complete file. "
                "Expected the full module with the modification applied. "
                f"(new_code={len(new_code)} chars, old_code={len(old_code)} chars)"
            )



        for token in REJECT_TOKENS:
            if token in new_code:
                return error_result(
                    f"LLM response contains invalid token '{token}'. "
                    "The model may not be following instructions properly."
                )

        if not new_code:
            return error_result(
                "LLM returned empty file content after cleaning."
            )

        # ⚡ Validation syntaxique réelle (Python uniquement).
        # Un fichier Python valide n'a PAS besoin de contenir de
        # fonction ('def'). Un script avec des imports et des
        # instructions, ou un module de constantes, sont valides.
        if language == "python":
            try:
                ast.parse(new_code)
            except SyntaxError as exc:
                return error_result(
                    "LLM response is not valid Python: "
                    f"{exc.msg} (line {exc.lineno})",
                    metadata={"path": path},
                )

        return new_code

    # ================================================================
    # RESULTATS SPECIFIQUES
    # ================================================================

    @staticmethod
    def _already_correct_result(
        path: str,
        language: str,
        old_code: str,
    ) -> ToolResult:
        source_hash = hashlib.sha256(old_code.encode("utf-8")).hexdigest()
        return ToolResult(
            success=True,
            output=None,
            error=None,
            metadata={
                "path": path,
                "language": language,
                "changed": False,
                "patch": None,
                "source_hash": source_hash,
                "target_hash": source_hash,
                "source_length": len(old_code),
                "target_length": len(old_code),
                "skipped": True,
                "reason": "Code already satisfies instructions",
            },
        )
