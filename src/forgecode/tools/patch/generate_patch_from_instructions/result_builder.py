# tools/patch/generate_patch_from_instructions/result_builder.py

"""Build the final ToolResult from old_code and new_code.

Handles:
    1. Invalid types (not str) -> error
    2. No change (hashes identical) -> success with changed=False
    3. Fragment (new_code < 50% of old_code) -> error (NEW)
    4. Invalid Python syntax -> error
    5. Empty diff -> error
    6. Invalid diff -> error
    7. Valid diff -> success with the patch
"""

from __future__ import annotations

import ast
import hashlib
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import ToolResult

from .diff_generator import generate_diff
from .errors import error_result
from .patch_validator import validate_generated_patch

logger = LoggerManager.get_logger(__name__)


# Minimum size ratio for a valid new_code (vs old_code).
# Below this, the new_code is considered a fragment and rejected.
_FRAGMENT_MIN_RATIO = 0.5


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _validate_python_syntax(code: str, path: str) -> str | None:
    """Validate that ``code`` is valid Python.

    Args:
        code: Source code.
        path: File path (for error messages).

    Returns:
        Error message if invalid, None otherwise.
    """
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return (
            f"Generated code is not valid Python: {exc}. "
            f"Path: {path}"
        )
    return None


def _normalize(code: str) -> str:
    """Normalize code for canonical hashing.

    Convention: trailing newline ALWAYS present.
    Consistent with hasher.hash_file() (patch_pipeline).

    Args:
        code: Source code.

    Returns:
        Normalized code (LF line endings, trailing newline).
    """
    normalized = code.replace("\r\n", "\n").replace("\r", "\n")
    if not normalized.endswith("\n"):
        normalized += "\n"
    return normalized


def _hash(code: str) -> str:
    """Compute SHA256 hash of ``code``.

    Args:
        code: Source code (already normalized).

    Returns:
        Hex digest.
    """
    return hashlib.sha256(code.encode("utf-8")).hexdigest()

def is_fragment(new_code: str, old_code: str) -> bool:
    """Return True if ``new_code`` is a fragment of ``old_code``.

    A fragment is a new_code strictly smaller than 50% of old_code.
    This indicates the LLM returned a partial file instead of the
    complete file. Used both by ``normalize_or_fail`` (to trigger
    retries) and by ``build_patch_result`` (final safety net).
    """
    new_norm = _normalize(new_code)
    old_norm = _normalize(old_code)
    if not old_norm:
        return False
    return len(new_norm) < len(old_norm) * _FRAGMENT_MIN_RATIO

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
    """Build the base metadata dict for a ToolResult."""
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


# ---------------------------------------------------------------------------
# RESULT BUILDERS
# ---------------------------------------------------------------------------


def _no_change_result(
    path: str,
    language: str,
    source_hash: str,
    target_hash: str,
    length: int,
) -> ToolResult:
    """Result for "no change needed" (hashes identical)."""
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


def _fragment_result(
    path: str,
    language: str,
    source_hash: str,
    target_hash: str,
    source_length: int,
    target_length: int,
) -> ToolResult:
    """Result for "new_code is a fragment" (too small vs old_code).

    A fragment (e.g. 60 chars vs 879 chars) indicates the LLM
    returned a partial file instead of the complete file. Applying
    such a patch would corrupt the file (reversed patch, removed
    lines, etc.). We reject it explicitly.
    """
    logger.warning(
        "⚠️ [GeneratePatch] new_code is a fragment "
        "(%d chars vs %d chars, < %d%%)",
        target_length,
        source_length,
        int(_FRAGMENT_MIN_RATIO * 100),
    )
    return ToolResult(
        success=False,
        output=None,
        error=(
            f"Generated code is a fragment "
            f"({target_length} chars vs {source_length} chars). "
            f"Expected the full file (>= {int(_FRAGMENT_MIN_RATIO * 100)}% "
            f"of original)."
        ),
        metadata=_base_metadata(
            path,
            language,
            source_hash,
            target_hash,
            source_length,
            target_length,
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
    """Result for "code changed but diff generation returned empty"."""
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
    """Result for "diff is invalid"."""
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
    """Result for "valid diff"."""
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


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------


def build_patch_result(
    path: str,
    language: str,
    old_code: str,
    new_code: str,
) -> ToolResult:
    """Build the final ToolResult from old_code and new_code.

    Cases handled:
        1. Invalid types -> error
        2. No change (hashes identical) -> success with changed=False
        3. Fragment (new_code < 50% of old_code) -> error
        4. Invalid Python syntax -> error
        5. Empty diff -> error
        6. Invalid diff -> error
        7. Valid diff -> success with the patch

    Args:
        path: File path.
        language: Programming language.
        old_code: Original file content.
        new_code: New file content (from LLM).

    Returns:
        ToolResult with the patch (or an error).
    """
    if not isinstance(old_code, str):
        return error_result(
            "old_code must be a string.",
            metadata={
                "path": path,
                "language": language,
                "changed": False,
                "patch": None,
            },
        )

    if not isinstance(new_code, str):
        return error_result(
            "new_code must be a string.",
            metadata={
                "path": path,
                "language": language,
                "changed": False,
                "patch": None,
            },
        )

    source_normalized = _normalize(old_code)
    target_normalized = _normalize(new_code)

    source_hash = _hash(source_normalized)
    target_hash = _hash(target_normalized)

    # 1. No change (hashes identical)
    if source_normalized == target_normalized:
        return _no_change_result(
            path, language, source_hash, target_hash, len(source_normalized)
        )

    # 2. Fragment check (new_code too small)
    if len(target_normalized) < len(source_normalized) * _FRAGMENT_MIN_RATIO:
        return _fragment_result(
            path,
            language,
            source_hash,
            target_hash,
            len(source_normalized),
            len(target_normalized),
        )

    # 3. Invalid Python syntax
    error = _validate_python_syntax(target_normalized, path)
    if error:
        return _invalid_patch_result(
            path,
            language,
            source_hash,
            target_hash,
            len(source_normalized),
            len(target_normalized),
            error,
        )

    # 4. Generate diff
    diff = generate_diff(
        path=path,
        old_code=source_normalized,
        new_code=target_normalized,
    )

    # 5. Empty diff
    if not diff.strip():
        return _empty_diff_result(
            path,
            language,
            source_hash,
            target_hash,
            len(source_normalized),
            len(target_normalized),
        )

    # 6. Invalid diff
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

    # 7. Valid diff
    return _success_result(
        path,
        language,
        diff,
        source_hash,
        target_hash,
        len(source_normalized),
        len(target_normalized),
    )


__all__ = ["build_patch_result", "is_fragment"]
