# sandbox/manager.py

"""Sandbox manager — path resolution and access control.

Centralise la résolution des chemins relatifs au workspace et
applique les protections :
- Interdit toute sortie de la sandbox (path traversal `..`)
- Interdit les chemins absolus
- Interdit le double préfixe du nom du sandbox
  (ex. `workspace/foo` quand le sandbox est déjà `workspace/`)
- Interdit l'accès aux dossiers protégés (`.git`, `.env`, `config`)
"""

from __future__ import annotations

from pathlib import Path

from forgecode.core.exceptions import SandboxError


class SandboxManager:
    """Sandbox root + secure path resolution.

    The sandbox root is resolved once at construction. All paths
    passed to `resolve()` must be relative to this root.
    """

    PROTECTED_DIRS = {".git", ".env", "config"}

    def __init__(self, root_dir: str):
        self.root = Path(root_dir).resolve()
        # Pre-computed for double-prefix detection (e.g. 'workspace')
        self._root_name = self.root.name

    # ---------------------------------------------------------
    # Résolution sécurisée d'un chemin
    # ---------------------------------------------------------
    def resolve(self, relative_path: str) -> Path:
        """Resolve `relative_path` against the sandbox root.

        Accepts:
        - Relative paths (resolved against root)
        - Absolute paths that are INSIDE the root (e.g. /tmp/pytest-.../sample.py
          when root is /tmp/pytest-...)

        Rejects:
        - Absolute paths that are OUTSIDE the root
        - Paths containing '..' (traversal)
        - Paths whose first component equals the sandbox root name
          (double-prefix: 'workspace/foo' when root is 'workspace')
        - Paths targeting a protected directory
        """
        if not relative_path:
            raise SandboxError("Empty path")

        path = Path(relative_path)

        # 1. Absolute paths: accept only if inside the sandbox root
        if path.is_absolute():
            resolved = path.resolve()
            if not self._is_inside(resolved):
                raise SandboxError(
                    f"Absolute path outside sandbox: {relative_path}"
                )
            return resolved

        # 2. Reject path traversal
        parts = path.parts
        if ".." in parts:
            raise SandboxError(
                f"Path traversal not allowed: {relative_path}"
            )

        # 3. Reject double-prefix
        if parts and parts[0] == self._root_name:
            raise SandboxError(
                f"Path '{relative_path}' starts with '{self._root_name}/', "
                f"which would resolve to {self.root / relative_path}. "
                f"Paths must be relative to the sandbox root "
                f"(no '{self._root_name}/' prefix)."
            )

        # 4. Resolve against root
        target = (self.root / relative_path).resolve()

        # 5. Ensure the resolved path stays inside the sandbox
        if not self._is_inside(target):
            raise SandboxError(
                f"Path escapes sandbox: {relative_path}"
            )

        # 6. Protected directories (matched by top-level segment,
        #    so that 'configuration/' does not match 'config')
        if parts and parts[0] in self.PROTECTED_DIRS:
            raise SandboxError(
                f"Access forbidden: {relative_path} is protected."
            )

        return target

    def _is_inside(self, target: Path) -> bool:
        """Return True iff `target` is inside the sandbox root."""
        try:
            target.relative_to(self.root)
        except ValueError:
            return False
        return True

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------
    def exists(self, relative_path: str) -> bool:
        return self.resolve(relative_path).exists()

    def is_file(self, relative_path: str) -> bool:
        return self.resolve(relative_path).is_file()

    def is_dir(self, relative_path: str) -> bool:
        return self.resolve(relative_path).is_dir()
