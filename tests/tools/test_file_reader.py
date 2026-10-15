# tests/tools/test_file_reader.py

from __future__ import annotations
import aiofiles
from forgecode.core.exceptions import SandboxError


class FileReader:
    """
    Lecture asynchrone de fichiers dans la sandbox.
    Si aucun context n'est fourni, lit directement (pour compatibilité tests).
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
            async with aiofiles.open(real_path, "r", encoding="utf-8") as f:
                return await f.read()
        except Exception as e:
            raise RuntimeError(f"Failed to read file {path}: {e}")
