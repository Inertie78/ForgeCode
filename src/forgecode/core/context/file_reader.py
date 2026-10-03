# core/context/file_reader.py

from __future__ import annotations

import os

from forgecode.core.exceptions import SandboxError
from forgecode.sandbox.manager import SandboxManager

MAX_FILE_SIZE = 200_000  # 200 KB


class ContextFileReader:
    """
    Lecture sécurisée alignée ForgeCode :
    - chemins relatifs → absolus
    - limite de taille
    - détection binaire
    - fallback propre
    """

    def __init__(
        self,
        workspace_root: str | None = None,
        sandbox: SandboxManager | None = None,
    ) -> None:
        self.workspace_root = workspace_root
        if sandbox is not None:
            self._sandbox = sandbox
        elif workspace_root is not None:
            self._sandbox = SandboxManager(workspace_root)
        else:
            self._sandbox = None   # mode legacy (tests)

    def _resolve_path(self, path: str) -> str:
        if self._sandbox is not None:
            return str(self._sandbox.resolve(path))
        # fallback legacy : comportement actuel
        if self.workspace_root and not os.path.isabs(path):
            return os.path.join(self.workspace_root, path)
        return path

    def _is_binary(self, data: bytes) -> bool:
        """Détecte si un fichier est binaire."""
        text_chars = bytearray({7, 8, 9, 10, 12, 13, 27}
                               | set(range(0x20, 0x100)) - {0x7f})
        return bool(data.translate(None, text_chars))

    def read(self, path: str) -> str:
        try:
            full_path = self._resolve_path(path)

            # 1. Taille max
            if os.path.getsize(full_path) > MAX_FILE_SIZE:
                return ""

            # 2. Lecture binaire pour détecter si c’est du texte
            with open(full_path, "rb") as f:
                raw = f.read()

            if self._is_binary(raw):
                return ""

            # 3. Décodage UTF‑8 propre
            return raw.decode("utf-8", errors="ignore")

        except SandboxError:
            raise   # ← sécurité : on propage
        except Exception:
            return ""   # ← I/O banale : on avale
