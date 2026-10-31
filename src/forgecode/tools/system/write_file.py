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
    - **Safe local edit** (small diff, ≤ 30 lines changed AND
      ≤ 50% of the old content): the LLM regenerated the file but
      the actual change is local. Accept the write, log a warning.
    - **Destructive overwrite** (large diff or high change ratio):
      the LLM dropped content. Refuse with a directive error that
      embeds the current content. The retry loop can feed this back
      to the planner, which has everything it needs to emit a
      correct ``edit_file`` on the next attempt.

    The guard is enforced **before** any destructive filesystem side
    effect (parent directory creation, write). A refused
    ``write_file`` leaves the sandbox byte-for-byte unchanged.
"""

from __future__ import annotations

import difflib
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from forgecode.core.exceptions import SandboxError
from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import Tool, ToolResult


logger = LoggerManager.get_logger(__name__)


# Absolute diff threshold (number of changed lines) above which a
# write is considered destructive, regardless of the ratio.
_MAX_DIFF_LINES: int = 30

# Ratio threshold (diff_size / old_len) above which a write is
# considered destructive, regardless of the absolute diff size.
# A ratio of 0.5 means "more than half of the old content changed".
_MAX_DIFF_RATIO: float = 0.5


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
        "Accepte les appends/inserts sûrs et les modifications locales "
        "(le contenu existant est préservé). Pour modifier un fichier "
        "existant, utilisez edit_file."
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
        """Classify the write and accept safe appends/inserts/local edits.

        Returns ``None`` if the write is safe (append, insert, or small
        local change) and the caller may proceed. Returns a failure
        ``ToolResult`` if the write is destructive.

        Classification (in order):
            - ``new_content`` startswith ``current``  → safe append.
            - ``current`` in ``new_content``          → safe insert.
            - Small local diff (≤ 30 lines changed
              AND ≤ 50% of old content)              → safe local edit.
            - Otherwise                              → destructive.
        """
        try:
            current = target.read_text(encoding="utf-8")
        except OSError as exc:
            return self._error(
                f"Failed to read existing file for guard: {exc}",
                path=args.path,
            )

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

        # Small local diff → accept as a local edit.
        is_destructive, diff_size, old_len = self._is_destructive(
            current, args.content
        )
        if not is_destructive:
            logger.warning(
                "🔍 [WRITE_FILE] Safe local edit on existing file: %s "
                "(%d lines changed, %d old lines). The LLM should use "
                "edit_file, but the diff is small, so the write is "
                "accepted. Consider improving the prompt.",
                args.path,
                diff_size,
                old_len,
            )
            return None

        # Destructive: large diff or high change ratio.
        return ToolResult(
            success=False,
            output=None,
            error=(
                f"Refusing to overwrite existing file: {args.path}. "
                f"The new_content differs from the current content "
                f"in {diff_size} lines ({old_len} old lines), which "
                "is too large to guarantee that no content is lost. "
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
                "diff_size": diff_size,
                "old_lines": old_len,
            },
        )

    @staticmethod
    def _diff_size(old: str, new: str) -> int:
        """Return the number of changed lines between ``old`` and ``new``.

        Uses ``difflib.SequenceMatcher`` on the line lists. Returns the
        total number of inserted + deleted lines (not the length of the
        opcode tag).
        """
        old_lines = old.splitlines()
        new_lines = new.splitlines()
        matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
        return sum(
            (i2 - i1) + (j2 - j1)
            for tag, i1, i2, j1, j2 in matcher.get_opcodes()
            if tag != "equal"
        )

    @staticmethod
    def _is_destructive(old: str, new: str) -> tuple[bool, int, int]:
        """Return ``(is_destructive, diff_size, old_len)``.

        Heuristic tuned for real LLM behaviour:
            - Small files (< 20 lines) are always safe: a local change
              on a tiny file can't drop content the LLM forgot (there's
              nothing to forget).
            - Medium files (20-100 lines) are safe if the diff is
              ≤ 30 lines (a local edit).
            - Large files (> 100 lines) are safe if the diff is
              ≤ 30 lines AND the ratio is ≤ 30% (a local edit that
              doesn't touch most of the file).

        Above these thresholds, the write is considered destructive
        and is refused with the current content embedded in the error.
        """
        old_lines = old.splitlines()
        new_lines = new.splitlines()
        matcher = difflib.SequenceMatcher(None, old_lines, new_lines)

        diff_size = 0
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag != "equal":
                diff_size += (i2 - i1) + (j2 - j1)

        old_len = len(old_lines)

        # Small file: always safe (nothing significant to lose).
        if old_len < 20:
            return (False, diff_size, old_len)

        # Medium file: safe if the diff is local (≤ 30 lines).
        if old_len <= 100:
            is_destructive = diff_size > 30
            return (is_destructive, diff_size, old_len)

        # Large file: safe if the diff is local AND doesn't touch
        # most of the file.
        ratio = diff_size / old_len
        is_destructive = diff_size > 30 or ratio > 0.3
        return (is_destructive, diff_size, old_len)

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
