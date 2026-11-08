# tests/tools/test_file_reader.py

"""FileReader helper for tests.

Uses ``forgecode.core.async_io.async_read_text`` (dedicated pool +
hard timeout) instead of aiofiles, so a stuck test cannot hang the
entire pytest process via aiofiles' shared default pool.
"""

from __future__ import annotations

from forgecode.core.async_io import async_read_text
from forgecode.core.exceptions import SandboxError


class FileReader:
    """Asynchronous file reader for tests (sandbox-aware).

    Sans contexte : lit directement (mode tests).
    Avec contexte + sandbox : résout dans la sandbox puis lit.
    """

    def __init__(self, context=None):
        self.context = context

    async def read(self, path: str) -> str:
        # Mode sandbox
        if self.context and hasattr(self.context, "sandbox"):
            try:
                resolved = self.context.sandbox.resolve(path)
            except SandboxError as e:
                raise RuntimeError(f"Invalid sandbox path {path}: {e}")
            real_path = resolved
        else:
            # Mode direct (tests)
            real_path = path

        try:
            return await async_read_text(real_path)
        except Exception as e:
            raise RuntimeError(f"Failed to read file {path}: {e}")
