# sandbox/manager.py

from __future__ import annotations
from pathlib import Path
from forgecode.core.exceptions import SandboxError


class SandboxManager:
    """
    Gestion centralisée de la sandbox.
    - Empêche toute sortie de workspace/
    - Protège les dossiers critiques
    - Fournit des helpers pour les tools
    """

    PROTECTED_DIRS = {".git", ".env", "config"}

    def __init__(self, root_dir: str):
        self.root = Path(root_dir).resolve()

    # ---------------------------------------------------------
    # Résolution sécurisée d’un chemin
    # ---------------------------------------------------------
    def resolve(self, relative_path: str) -> Path:
        target = (self.root / relative_path).resolve()

        # Interdiction de sortir de la sandbox
        if not str(target).startswith(str(self.root)):
            raise SandboxError(f"Chemin hors sandbox : {relative_path}")

        # Interdiction d’accéder aux dossiers protégés
        for protected in self.PROTECTED_DIRS:
            if relative_path.strip("/").startswith(protected):
                raise SandboxError(f"Accès interdit : {relative_path} est protégé.")

        return target

    # ---------------------------------------------------------
    # Vérification d’existence
    # ---------------------------------------------------------
    def exists(self, relative_path: str) -> bool:
        return self.resolve(relative_path).exists()

    # ---------------------------------------------------------
    # Vérification fichier
    # ---------------------------------------------------------
    def is_file(self, relative_path: str) -> bool:
        return self.resolve(relative_path).is_file()

    # ---------------------------------------------------------
    # Vérification dossier
    # ---------------------------------------------------------
    def is_dir(self, relative_path: str) -> bool:
        return self.resolve(relative_path).is_dir()
