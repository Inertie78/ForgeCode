# tools/system/extract_to_file/tool.py

"""Tool ExtractToFileTool — lit un fichier source, génère un contenu
extrait via LLM, écrit dans un nouveau fichier cible.

Architecture :
    1. Valider args (source/target/instructions)
    2. Résoudre les chemins dans la sandbox
    3. Vérifier que source existe et est un fichier
    4. Vérifier que target N'EXISTE PAS (protection anti-écrasement)
    5. Lire source
    6. Appeler LLM avec prompt d'extraction
    7. Nettoyer la réponse (fences, tokens)
    8. Valider la syntaxe du résultat
    9. Retourner ToolResult avec output=contenu (PAS un patch)

Contrairement à generate_patch_from_instructions qui produit un
UNIFIED DIFF, ce tool produit un CONTENU COMPLET destiné à être
écrit tel quel dans target. Le pipeline (handlers/edit) écrit
directement target avec ce contenu.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import aiofiles

from forgecode.core.logger import LoggerManager
from forgecode.models.core.base import BaseLLM
from forgecode.tools.base_tool import Tool, ToolResult

from .args import ExtractToFileArgs
from .errors import error_result, success_result
from .prompt_builder import build_system_prompt, build_user_prompt


logger = LoggerManager.get_logger(__name__)


# ============================================================================
# CONSTANTES
# ============================================================================

# Tokens interdits dans la réponse LLM (indicateurs de fence ou de prompt)
_FORBIDDEN_TOKENS: tuple[str, ...] = (
    "```",
    "ActionInput:",
    "Observation:",
    "Thought:",
)

# Longueur minimale du contenu généré (filtre les réponses triviales)
_MIN_CONTENT_LENGTH: int = 10


# ============================================================================
# TOOL
# ============================================================================


class ExtractToFileTool(Tool):
    """
    Extrait du code d'un fichier source pour créer un nouveau fichier.

    Le contenu généré est retourné **complet** (pas un patch). Le pipeline
    l'écrit tel quel dans `target`.
    """

    name = "extract_to_file"

    description = (
        "Extract code from an existing file and CREATE a NEW file "
        "with the extracted content. Reads `source`, generates the "
        "extracted content via LLM, and writes it to `target`. "
        "The `target` file must NOT already exist."
    )

    def __init__(
        self,
        llm: BaseLLM | None = None,
        context: Any = None,
    ) -> None:
        super().__init__(context=context)

        if llm is not None:
            self.llm = llm
            logger.info("🔍 [ExtractToFile] Using provided LLM: %r", llm)
            return

        self.llm = self._resolve_llm_from_context()

        if self.llm is None:
            logger.warning(
                "⚠️ [ExtractToFile] No LLM available at construction"
            )

    def _resolve_llm_from_context(self) -> BaseLLM | None:
        """Résout le LLM depuis le contexte si disponible."""
        # Réutilise la logique du model_selector de generate_patch
        # pour garder un comportement cohérent.
        try:
            from forgecode.tools.patch.generate_patch_from_instructions import (
                model_selector,
            )
            return model_selector.get_best_model_from_context(self.context)
        except Exception:  # noqa: BLE001 — pylint: disable=broad-except
            return None

    # ------------------------------------------------------------------
    # RUN
    # ------------------------------------------------------------------

    async def run(self, **kwargs: Any) -> ToolResult:
        """Point d'entrée : extraction complète source → target."""
        try:
            args = ExtractToFileArgs(**kwargs)
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return error_result(f"Invalid arguments: {exc}")

        llm = self.llm
        if llm is None:
            return error_result(
                "LLM is not configured for extract_to_file."
            )

        # 1. Résolution des chemins dans la sandbox
        paths = self._resolve_paths(args.source, args.target)
        if isinstance(paths, ToolResult):
            return paths

        source_path, target_path = paths

        # 2. Vérifications d'existence
        validation = self._validate_paths(source_path, target_path, args)
        if isinstance(validation, ToolResult):
            return validation

        # 3. Lecture du fichier source
        source_content = await self._read_source(source_path, args.source)
        if isinstance(source_content, ToolResult):
            return source_content

        # 4. Génération via LLM
        generated = await self._generate(
            llm=llm,
            args=args,
            source_content=source_content,
        )
        if isinstance(generated, ToolResult):
            return generated

        # 5. Construction du résultat final
        return self._build_result(
            args=args,
            source_content=source_content,
            generated_content=generated,
        )

    # ------------------------------------------------------------------
    # PATH RESOLUTION
    # ------------------------------------------------------------------

    def _resolve_paths(
        self,
        source: str,
        target: str,
    ) -> tuple[Path, Path] | ToolResult:
        """Résout source et target dans la sandbox."""
        sandbox = self.get_sandbox()
        if sandbox is None:
            return error_result(
                "extract_to_file: sandbox is not initialized"
            )

        try:
            source_path = Path(sandbox.resolve(source)).resolve()
            target_path = Path(sandbox.resolve(target)).resolve()
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return error_result(
                f"Invalid path resolution: {exc}",
                metadata={"source": source, "target": target},
            )

        # Vérifier que les deux restent dans la sandbox
        try:
            sandbox_root = Path(sandbox.root).resolve()
            source_path.relative_to(sandbox_root)
            target_path.relative_to(sandbox_root)
        except (OSError, ValueError) as exc:
            return error_result(
                f"Path escapes sandbox: {exc}",
                metadata={"source": source, "target": target},
            )

        return source_path, target_path

    def _validate_paths(
        self,
        source_path: Path,
        target_path: Path,
        args: ExtractToFileArgs,
    ) -> None | ToolResult:
        """Vérifie existence source, absence target."""
        if not source_path.exists():
            return error_result(
                f"Source file does not exist: {args.source}",
                metadata={"source": args.source},
            )

        if not source_path.is_file():
            return error_result(
                f"Source is not a file: {args.source}",
                metadata={"source": args.source},
            )

        if target_path.exists():
            return error_result(
                f"Target file already exists: {args.target} "
                "(extract_to_file only creates new files)",
                metadata={"target": args.target},
            )

        return None

    # ------------------------------------------------------------------
    # FILE READING
    # ------------------------------------------------------------------

    async def _read_source(
        self,
        source_path: Path,
        source_display: str,
    ) -> str | ToolResult:
        """Lit le fichier source en UTF-8."""
        try:
            async with aiofiles.open(
                source_path, "r", encoding="utf-8"
            ) as file:
                return await file.read()
        except UnicodeDecodeError as exc:
            return error_result(
                f"Source file is not valid UTF-8: {exc}",
                metadata={"source": source_display},
            )
        except OSError as exc:
            return error_result(
                f"Failed to read source file: {exc}",
                metadata={"source": source_display},
            )

    # ------------------------------------------------------------------
    # LLM GENERATION
    # ------------------------------------------------------------------

    async def _generate(
        self,
        llm: BaseLLM,
        args: ExtractToFileArgs,
        source_content: str,
    ) -> str | ToolResult:
        """Appelle le LLM et valide la réponse."""
        system_prompt = build_system_prompt(args.language)
        user_prompt = build_user_prompt(
            source=args.source,
            target=args.target,
            source_content=source_content,
            instructions=args.instructions,
        )

        # Appel LLM
        try:
            request = llm.build_request(
                system_prompt=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
                tools=None,
                tool_choice=None,
            )
            response = await llm.complete(request)
        except Exception as exc:  # noqa: BLE001 — pylint: disable=broad-except
            return error_result(f"LLM error: {exc}")

        if response is None:
            return error_result("LLM returned no response.")

        text = getattr(response, "text", None)
        if not isinstance(text, str):
            return error_result(
                "LLM response does not contain valid text."
            )

        # Nettoyage (fences markdown, lignes de prompt)
        cleaned = self._clean_output(text)

        # Validation
        error = self._validate_output(cleaned, args)
        if error is not None:
            return error_result(error)

        return cleaned

    @staticmethod
    def _clean_output(text: str) -> str:
        """
        Nettoie la réponse LLM : retire les fences markdown
        et les lignes de prompt éventuelles.
        """
        code = text.replace("\r\n", "\n").replace("\r", "\n")

        # Extraire entre fences si présentes
        if "```" in code:
            lines = code.splitlines()
            inside = False
            kept: list[str] = []
            for line in lines:
                if line.strip().startswith("```"):
                    inside = not inside
                    continue
                if inside:
                    kept.append(line)
            if kept:
                code = "\n".join(kept)

        # Retirer tokens interdits
        for token in _FORBIDDEN_TOKENS:
            code = code.replace(token, "")

        return code.strip()

    @staticmethod
    def _validate_output(
        content: str,
        args: ExtractToFileArgs,
    ) -> str | None:
        """Valide la sortie LLM. Retourne None si OK, message sinon."""
        if not content:
            return "LLM returned empty content."

        if len(content) < _MIN_CONTENT_LENGTH:
            return (
                f"LLM content too short ({len(content)} chars, "
                f"minimum {_MIN_CONTENT_LENGTH})."
            )

        if len(content) > args.max_output:
            return (
                f"LLM content too long "
                f"({len(content)} chars > {args.max_output})."
            )

        # Validation syntaxique Python
        if args.language == "python":
            try:
                ast.parse(content)
            except SyntaxError as exc:
                return (
                    f"Generated content is not valid Python: "
                    f"{exc.msg} (line {exc.lineno})"
                )

        return None

    # ------------------------------------------------------------------
    # RESULT
    # ------------------------------------------------------------------

    @staticmethod
    def _build_result(
        args: ExtractToFileArgs,
        source_content: str,
        generated_content: str,
    ) -> ToolResult:
        """Construit le ToolResult final."""
        return success_result(
            content=generated_content,
            metadata={
                "source": args.source,
                "target": args.target,
                "language": args.language,
                "instructions": args.instructions,
                "source_length": len(source_content),
                "target_length": len(generated_content),
                "operation": "extract",
                "changed": True,
            },
        )


__all__ = ["ExtractToFileTool"]
