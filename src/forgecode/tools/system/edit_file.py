# tools/system/edit_file.py

"""Edit an existing file by exact string replacement.

Design rationale:
    ``write_file`` is unsafe for modifications: the LLM regenerates the
    whole file from memory and silently drops content it forgot. This
    tool uses anchored search/replace: ``old_string`` must match the
    current file content exactly, otherwise the edit is rejected. The
    system — not the LLM — guarantees accumulation.

Contract:
    - ``old_string`` must be non-empty and must occur in the file.
    - If ``old_string`` occurs more than once and ``replace_all`` is
      False, the edit is rejected (the LLM must provide more context).
    - ``new_string`` may be empty (deletion).
    - ``old_string == new_string`` is rejected as a no-op.

Success metadata:
    ``path``, ``replaced`` (int), ``old_length``, ``new_length``,
    ``existed_before`` (always True for a successful edit).

Failure metadata:
    ``path``, plus context-dependent ``occurrences`` and
    ``current_length`` when the failure is an anchor mismatch.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError, model_validator

from forgecode.core.exceptions import SandboxError
from forgecode.tools.base_tool import Tool, ToolResult


# Refuse to load files larger than this into memory for a string edit.
# A search/replace is an in-memory operation; a multi-megabyte file is
# almost always a mistake (binary, log, generated artifact).
_MAX_EDIT_BYTES: int = 5 * 1024 * 1024


class EditFileArgs(BaseModel):
    """Arguments for :class:`EditFileTool`.

    Validation rules:
        - ``path`` and ``old_string`` are non-empty.
        - ``old_string != new_string`` (no-op edits are rejected).
    """

    path: str = Field(
        ...,
        min_length=1,
        description="Chemin relatif dans la sandbox",
    )
    old_string: str = Field(
        ...,
        min_length=1,
        description="Chaîne exacte à remplacer (doit exister dans le fichier)",
    )
    new_string: str = Field(
        default="",
        description="Chaîne de remplacement (peut être vide pour supprimer)",
    )
    replace_all: bool = Field(
        default=False,
        description=(
            "Remplacer toutes les occurrences "
            "(sinon old_string doit être unique)"
        ),
    )

    @model_validator(mode="after")
    def _reject_identical(self) -> "EditFileArgs":
        """Reject no-op edits early, before touching the filesystem."""
        if self.old_string == self.new_string:
            raise ValueError(
                "old_string and new_string are identical (no-op edit)"
            )
        return self


class EditFileTool(Tool):
    """Anchored search/replace editor.

    See module docstring for the full contract. The tool never rewrites
    the file from scratch: it reads the current content, verifies the
    anchor, applies the replacement, and writes back. If the anchor is
    missing or ambiguous, the file is left untouched.
    """

    name = "edit_file"
    description = (
        "Remplace une chaîne exacte dans un fichier existant. "
        "old_string doit correspondre exactement au contenu actuel. "
        "Échoue si old_string est absent ou non unique "
        "(sauf replace_all=True)."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """Apply an anchored search/replace.

        Args:
            **kwargs: Forwarded to :class:`EditFileArgs`.

        Returns:
            ``ToolResult`` with ``success=False`` on any validation,
            anchor, or I/O error. ``success=True`` only after the
            replacement has been durably written to disk.
        """
        try:
            args = EditFileArgs(**kwargs)
        except ValidationError as exc:
            return self._error(
                f"Invalid arguments: {exc}",
                path=kwargs.get("path", ""),
            )

        target_or_err = self._resolve_target(args.path)
        if isinstance(target_or_err, ToolResult):
            return target_or_err
        target = target_or_err

        current_or_err = self._read_existing(target, args.path)
        if isinstance(current_or_err, ToolResult):
            return current_or_err
        current = current_or_err

        replace_or_err = self._apply_replacement(current, args)
        if isinstance(replace_or_err, ToolResult):
            return replace_or_err
        updated, replaced = replace_or_err

        write_err = self._write(target, updated, args.path)
        if write_err is not None:
            return write_err

        return self._success(
            target=target,
            path=args.path,
            current=current,
            updated=updated,
            replaced=replaced,
        )

    # ------------------------------------------------------------------
    # HELPERS
    # ------------------------------------------------------------------

    def _error(self, message: str, path: str = "") -> ToolResult:
        """Build a uniform failure ``ToolResult``."""
        return ToolResult(
            success=False,
            output=None,
            error=message,
            metadata={"path": path},
        )

    def _resolve_target(self, path: str) -> Path | ToolResult:
        """Resolve ``path`` under the sandbox and check it is a regular file.

        Returns the resolved :class:`Path` on success, or a failure
        ``ToolResult`` (sandbox missing, escape attempt, not a file).
        """
        sandbox = self.get_sandbox()
        if sandbox is None:
            return self._error("EditFileTool: sandbox not initialized", path)

        try:
            target = sandbox.resolve(path)
        except SandboxError as exc:
            return self._error(str(exc), path)
        except Exception as exc:  # noqa: BLE001 — resolve() can raise broadly
            return self._error(f"Failed to resolve path: {exc}", path)

        if not target.exists() or not target.is_file():
            return self._error(f"File does not exist: {path}", path)

        return target

    def _read_existing(self, target: Path, path: str) -> str | ToolResult:
        """Check size, read the file, and return its current content.

        Returns the file content as ``str`` on success, or a failure
        ``ToolResult`` (stat error, file too large, invalid UTF-8,
        read error).
        """
        try:
            size = target.stat().st_size
        except OSError as exc:
            return self._error(f"Failed to stat file: {exc}", path)

        if size > _MAX_EDIT_BYTES:
            return ToolResult(
                success=False,
                output=None,
                error=(
                    f"File too large for edit_file: {path} "
                    f"({size} bytes > {_MAX_EDIT_BYTES})"
                ),
                metadata={"path": path, "size": size},
            )

        try:
            return target.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            return self._error(
                f"File is not valid UTF-8: {path} ({exc}). "
                "edit_file only handles text files.",
                path,
            )
        except OSError as exc:
            return self._error(f"Failed to read file: {exc}", path)

    def _apply_replacement(
        self, current: str, args: EditFileArgs
    ) -> tuple[str, int] | ToolResult:
        """Verify the anchor, apply the replacement, return ``(updated, n)``.

        Returns ``(updated_content, replaced_count)`` on success, or a
        failure ``ToolResult`` (anchor missing, ambiguous without
        ``replace_all``).
        """
        occurrences = current.count(args.old_string)

        if occurrences == 0:
            return ToolResult(
                success=False,
                output=None,
                error=(
                    f"old_string not found in {args.path}. "
                    "The file may have changed since last read; re-read it."
                ),
                metadata={
                    "path": args.path,
                    "occurrences": 0,
                    "current_length": len(current),
                },
            )

        if occurrences > 1 and not args.replace_all:
            return ToolResult(
                success=False,
                output=None,
                error=(
                    f"old_string occurs {occurrences} times in {args.path}; "
                    "provide more context or set replace_all=True."
                ),
                metadata={
                    "path": args.path,
                    "occurrences": occurrences,
                },
            )

        if args.replace_all:
            return (
                current.replace(args.old_string, args.new_string),
                occurrences,
            )
        return (
            current.replace(args.old_string, args.new_string, 1),
            1,
        )

    def _write(
        self, target: Path, updated: str, path: str
    ) -> ToolResult | None:
        """Write ``updated`` to ``target``.

        Returns ``None`` on success, or a failure ``ToolResult`` on I/O
        error.
        """
        try:
            target.write_text(updated, encoding="utf-8")
        except OSError as exc:
            return self._error(f"Failed to write file: {exc}", path)
        return None

    def _success(
        self,
        *,
        target: Path,
        path: str,
        current: str,
        updated: str,
        replaced: int,
    ) -> ToolResult:
        """Build the success ``ToolResult``.

        ``display_path`` is the ``path`` argument as passed to ``run()``.
        It is already sandbox-relative by contract, and normalising it
        against ``sandbox.root`` would require a second ``get_sandbox()``
        call that the type checker can't prove is non-None. Keep it simple.
        """
        return ToolResult(
            success=True,
            output=f"File edited: {path} ({replaced} replacement(s))",
            error=None,
            metadata={
                "path": path,
                "replaced": replaced,
                "old_length": len(current),
                "new_length": len(updated),
                "existed_before": True,
            },
        )
