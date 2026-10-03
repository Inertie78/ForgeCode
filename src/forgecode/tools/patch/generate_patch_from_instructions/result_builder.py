# tools/patch/generate_patch_from_instructions/result_builder.py

from __future__ import annotations

import hashlib
import ast
from forgecode.core.logger import LoggerManager
from typing import Any

from forgecode.tools.base_tool import ToolResult

from .diff_generator import generate_diff
from .errors import error_result
from .patch_validator import validate_generated_patch

logger = LoggerManager.get_logger(__name__)

def _validate_python_syntax(code: str, path: str) -> str | None:
    """Vérifie que `code` est du Python valide."""
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return (
            f"Generated code is not valid Python: {exc}. "
            f"Path: {path}"
        )
    return None

def _normalize(code: str) -> str:
    """
    Normalise le code pour le hash canonique.

    Convention : trailing newline TOUJOURS présent.
    Cohérent avec hasher.hash_file() (patch_pipeline).
    """
    normalized = code.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.endswith("\n"):
        normalized += "\n"
    return normalized


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def _base_metadata(
    path: str,
    language: str,
    source_hash: str,
    target_hash: str,
    source_length: int,
    target_length: int,
    changed: bool,
    patch: str | None,
) -> dict[str, Any]:
    return {
        "path": path,
        "language": language,
        "changed": changed,
        "patch": patch,
        "source_hash": source_hash,
        "target_hash": target_hash,
        "source_length": source_length,
        "target_length": target_length,
    }


def _no_change_result(
    path: str,
    language: str,
    source_hash: str,
    target_hash: str,
    length: int,
) -> ToolResult:
    logger.info(
        "🔍 [GeneratePatch] No changes needed, file already correct"
    )
    return ToolResult(
        success=True,
        output=None,
        error=None,
        metadata=_base_metadata(
            path,
            language,
            source_hash,
            target_hash,
            length,
            length,
            changed=False,
            patch=None,
        ),
    )


def _empty_diff_result(
    path: str,
    language: str,
    source_hash: str,
    target_hash: str,
    source_length: int,
    target_length: int,
) -> ToolResult:
    return ToolResult(
        success=False,
        output=None,
        error="Code changed but unified diff generation returned an empty patch.",
        metadata=_base_metadata(
            path,
            language,
            source_hash,
            target_hash,
            source_length,
            target_length,
            changed=True,
            patch=None,
        ),
    )


def _invalid_patch_result(
    path: str,
    language: str,
    source_hash: str,
    target_hash: str,
    source_length: int,
    target_length: int,
    validation_error: str,
) -> ToolResult:
    return ToolResult(
        success=False,
        output=None,
        error=validation_error,
        metadata=_base_metadata(
            path,
            language,
            source_hash,
            target_hash,
            source_length,
            target_length,
            changed=True,
            patch=None,
        ),
    )


def _success_result(
    path: str,
    language: str,
    diff: str,
    source_hash: str,
    target_hash: str,
    source_length: int,
    target_length: int,
) -> ToolResult:
    return ToolResult(
        success=True,
        output=diff,
        error=None,
        metadata=_base_metadata(
            path,
            language,
            source_hash,
            target_hash,
            source_length,
            target_length,
            changed=True,
            patch=diff,
        ),
    )


def build_patch_result(
    path: str,
    language: str,
    old_code: str,
    new_code: str,
) -> ToolResult:
    """
    Construit le ToolResult final à partir de l'ancien et du nouveau code.

    Cas gérés :
        1. Types invalides → erreur
        2. Pas de changement (hash identiques) → succès avec changed=False
        3. Changement sans diff → erreur
        4. Diff invalide → erreur
        5. Diff valide → succès avec le patch
    """
    if not isinstance(old_code, str):
        return error_result(
            "old_code must be a string.",
            metadata={"path": path, "language": language, "changed": False, "patch": None},
        )

    if not isinstance(new_code, str):
        return error_result(
            "new_code must be a string.",
            metadata={"path": path, "language": language, "changed": False, "patch": None},
        )

    source_normalized = _normalize(old_code)
    target_normalized = _normalize(new_code)

    source_hash = _hash(source_normalized)
    target_hash = _hash(target_normalized)

    if source_normalized == target_normalized:
        return _no_change_result(
            path, language, source_hash, target_hash, len(source_normalized)
        )

    error = _validate_python_syntax(target_normalized, path)
    if error:
        return _invalid_patch_result(
            path, language,
            source_hash, target_hash,
            len(source_normalized), len(target_normalized),
            error,
        )

    diff = generate_diff(
        path=path,
        old_code=source_normalized,
        new_code=target_normalized,
    )

    if not diff.strip():
        return _empty_diff_result(
            path,
            language,
            source_hash,
            target_hash,
            len(source_normalized),
            len(target_normalized),
        )

    validation_error = validate_generated_patch(diff)
    if validation_error is not None:
        return _invalid_patch_result(
            path,
            language,
            source_hash,
            target_hash,
            len(source_normalized),
            len(target_normalized),
            validation_error,
        )

    return _success_result(
        path,
        language,
        diff,
        source_hash,
        target_hash,
        len(source_normalized),
        len(target_normalized),
    )
