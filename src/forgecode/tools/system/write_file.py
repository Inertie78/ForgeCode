# tools/system/write_file.py

"""Create a new file in the sandbox.

Contract:
    - By default, ``write_file`` refuses to overwrite an existing file
      **destructively**. Modifications must go through ``edit_file``,
      whose anchored search/replace guarantees that unrelated content
      is preserved.
    - ``force_overwrite=True`` bypasses the guard and writes the full
      content. Use it only when a full rewrite is genuinely intended
      (e.g. regeneration of a generated file, or a tool that modifies
      a file after deterministic verification — see ``ast_edit``).

Smart fallback (defence-in-depth against LLM tool-choice errors):
    Local LLMs often emit ``write_file`` on existing files, ignoring
    the planner prompt that forbids it. Rather than lose data or block
    legitimate work, the guard classifies the write:

    - **Safe append** (``new_content`` starts with the current content):
      the LLM added content after the existing body. Accept the write,
      log a warning, and let it through. No data can be lost.
    - **Safe insert** (the current content is a substring of
      ``new_content``): the LLM inserted content inside the existing
      body. Accept the write, log a warning. No data can be lost.
    - **Destructive overwrite** (``new_content`` does not contain the
      current content): the LLM dropped content. Refuse with a
      directive error that embeds the current content. The retry loop
      can feed this back to the planner, which has everything it needs
      to emit a correct ``edit_file`` on the next attempt.

    The guard is enforced **before** any destructive filesystem side
    effect (parent directory creation, write). A refused
    ``write_file`` leaves the sandbox byte-for-byte unchanged.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from forgecode.core.exceptions import SandboxError
from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import Tool, ToolResult


logger = LoggerManager.get_logger(__name__)


class WriteFileArgs(BaseModel):
    """Arguments for :class:`WriteFileTool`."""

    path: str = Field(..., min_length=1)
    content: str = Field(...)
    force_overwrite: bool = Field(
        default=False,
        description=(
            "Doit être True pour écraser un fichier existant. "
            "Préférez edit_file pour modifier un fichier existant."
        ),
    )


class WriteFileTool(Tool):
    """Write a full file, refusing destructive overwrites by default."""

    name = "write_file"
    description = (
        "Écrit un nouveau fichier dans la sandbox. "
        "Refuse d'écraser un fichier existant sauf force_overwrite=True. "
        "Accepte les appends/inserts sûrs (le contenu existant est "
        "préservé). Pour modifier un fichier existant, utilisez edit_file."
    )

    async def run(self, **kwargs: Any) -> ToolResult:
        """Write ``content`` to ``path`` under the smart overwrite guard.

        Args:
            **kwargs: Forwarded to :class:`WriteFileArgs`.

        Returns:
            ``ToolResult``. On a destructive refusal, the failure
            carries ``metadata["blocked"] = "destructive_overwrite"``
            and embeds the current file content in ``error`` so the
            retry loop can feed it back to the planner.
        """
        try:
            args = WriteFileArgs(**kwargs)
        except ValidationError as exc:
            return self._error(
                f"Invalid arguments: {exc}",
                path=kwargs.get("path", ""),
            )

        target_or_err = self._resolve_target(args.path)
        if isinstance(target_or_err, ToolResult):
            return target_or_err
        target = target_or_err

        existed_before = target.exists()

        if existed_before and not args.force_overwrite:
            guard_err = self._smart_overwrite_guard(target, args)
            if guard_err is not None:
                return guard_err

        mkdir_err = self._ensure_parent(target, args.path)
        if mkdir_err is not None:
            return mkdir_err

        write_err = self._write(target, args.content, args.path)
        if write_err is not None:
            return write_err

        return self._success(target, args.path, args.content, existed_before)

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
        """Resolve ``path`` under the sandbox and check it is not a directory.

        Returns the resolved :class:`Path` on success, or a failure
        ``ToolResult`` (sandbox missing, escape attempt, target is a
        directory). A non-existent file is valid for this tool (we
        create it), unlike ``edit_file``.
        """
        sandbox = self.get_sandbox()
        if sandbox is None:
            return self._error("WriteFileTool: sandbox not initialized", path)

        try:
            target = sandbox.resolve(path)
        except SandboxError as exc:
            return self._error(str(exc), path)
        except Exception as exc:  # noqa: BLE001 — resolve() can raise broadly
            return self._error(f"Failed to resolve path: {exc}", path)

        if target.exists() and not target.is_file():
            return self._error(f"Target is not a file: {path}", path)

        return target

    def _smart_overwrite_guard(
        self, target: Path, args: WriteFileArgs
    ) -> ToolResult | None:
        """Classify the write and accept safe appends/inserts.

        Returns ``None`` if the write is safe (append or insert) and
        the caller may proceed. Returns a failure ``ToolResult`` if
        the write is destructive.

        Classification:
            - ``new_content`` startswith ``current`` → safe append.
            - ``current`` in ``new_content``            → safe insert.
            - otherwise                                  → destructive.
        """
        try:
            current = target.read_text(encoding="utf-8")
        except OSError as exc:
            return self._error(
                f"Failed to read existing file for guard: {exc}",
                path=args.path,
            )

        # Trivial case: empty current file. Any write is safe.
        if not current:
            return None

        if args.content.startswith(current):
            logger.warning(
                "🔍 [WRITE_FILE] Safe append on existing file: %s. "
                "The LLM should use edit_file, but the data is "
                "preserved (new_content starts with current).",
                args.path,
            )
            return None

        if current in args.content:
            logger.warning(
                "🔍 [WRITE_FILE] Safe insert on existing file: %s. "
                "The LLM should use edit_file, but the data is "
                "preserved (current content is a substring of "
                "new_content).",
                args.path,
            )
            return None

        # Destructive: new_content does not contain the current content.
        # Refuse with the current content embedded, so the retry loop can
        # feed it back to the planner.
        return ToolResult(
            success=False,
            output=None,
            error=(
                f"Refusing to overwrite existing file: {args.path}. "
                "The new_content does NOT contain the current content, "
                "so writing it would LOSE data. "
                "Use edit_file with old_string/new_string instead. "
                f"Current content ({len(current)} chars):\n"
                f"---BEGIN CURRENT {args.path}---\n"
                f"{current}\n"
                f"---END CURRENT {args.path}---"
            ),
            metadata={
                "path": args.path,
                "existed_before": True,
                "blocked": "destructive_overwrite",
                "current_length": len(current),
            },
        )

    def _ensure_parent(self, target: Path, path: str) -> ToolResult | None:
        """Create the parent directory if needed.

        Returns ``None`` on success, or a failure ``ToolResult`` on I/O
        error.
        """
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return self._error(
                f"Failed to create parent directory: {exc}", path
            )
        return None

    def _write(
        self, target: Path, content: str, path: str
    ) -> ToolResult | None:
        """Write ``content`` to ``target``.

        Returns ``None`` on success, or a failure ``ToolResult`` on I/O
        error.
        """
        try:
            target.write_text(content, encoding="utf-8")
        except OSError as exc:
            return self._error(f"Failed to write file: {exc}", path)
        return None

    def _success(
        self,
        target: Path,
        path: str,
        content: str,
        existed_before: bool,
    ) -> ToolResult:
        """Build the success ``ToolResult``.

        ``display_path`` is the ``path`` argument as passed to ``run()``.
        It is already sandbox-relative by contract.
        """
        return ToolResult(
            success=True,
            output=f"File written: {path}",
            error=None,
            metadata={
                "path": path,
                "bytes": len(content.encode("utf-8")),
                "characters": len(content),
                "existed_before": existed_before,
            },
        )
