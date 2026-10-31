# core/indexer/scanner.py

"""ProjectScanner — list workspace files enriched with project metadata.

A thin wrapper over :class:`FileScanner` (bloc 6) that:

- filters to extensions listed in ``SUPPORTED_CODE_EXTENSIONS``
- attaches per-file metadata (extension, size, language)
- returns frozen ``ScannedFile`` instances (immutability)

No file content is read here — this is a pure metadata pass.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Final

from forgecode.core.constants import SUPPORTED_CODE_EXTENSIONS
from forgecode.core.context.file_scanner import FileScanner
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# Extension → language. Kept local to this module because
# ``SUPPORTED_CODE_EXTENSIONS`` (constants.py) is an ordered tuple
# of extensions only, and bloc 8 chantier 1 forbids touching constants.
_EXT_TO_LANGUAGE: Final[dict[str, str]] = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescriptreact",
    ".js": "javascript",
    ".jsx": "javascriptreact",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".cpp": "cpp",
    ".c": "c",
    ".cs": "csharp",
    ".php": "php",
    ".rb": "ruby",
    ".swift": "swift",
}


@dataclass(frozen=True)
class ScannedFile:
    """A single source file with project-level metadata.

    Attributes:
        path: POSIX-style path relative to the project root.
        extension: Lowercased extension including the dot (e.g. ``".py"``).
        size_bytes: File size on disk, in bytes.
        language: Detected language name, or ``None`` if unknown.
    """

    path: str
    extension: str
    size_bytes: int
    language: str | None


class ProjectScanner:
    """Scan a project root for source files with metadata.

    Example:
        >>> scanner = ProjectScanner("/path/to/project")
        >>> files = scanner.scan()
        >>> files[0].language
        'python'
    """

    def __init__(self, root: str) -> None:
        self._root = root
        self._file_scanner = FileScanner()

    def scan(self) -> list[ScannedFile]:
        """Return source files under ``root`` with metadata attached.

        Files whose extension is not in ``SUPPORTED_CODE_EXTENSIONS``
        are filtered out. Files that became unreadable between scan
        and stat are logged and skipped (no exception raised).
        """
        supported = set(SUPPORTED_CODE_EXTENSIONS)
        results: list[ScannedFile] = []

        for rel_path in self._file_scanner.scan(self._root):
            ext = os.path.splitext(rel_path)[1].lower()
            if ext not in supported:
                continue

            abs_path = os.path.join(self._root, rel_path)
            try:
                size = os.path.getsize(abs_path)
            except OSError as exc:
                logger.warning(
                    "ProjectScanner: skip unreadable file %s (%s)",
                    rel_path,
                    exc,
                )
                continue

            results.append(
                ScannedFile(
                    path=rel_path,
                    extension=ext,
                    size_bytes=size,
                    language=_EXT_TO_LANGUAGE.get(ext),
                )
            )

        logger.debug(
            "ProjectScanner: %d source file(s) under %s",
            len(results),
            self._root,
        )
        return results


__all__ = ["ProjectScanner", "ScannedFile"]
