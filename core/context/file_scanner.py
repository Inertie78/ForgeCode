# core/context/file_scanner.py

import os

IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".idea",
    ".vscode",
    ".pytest_cache",
}

IGNORE_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg",
    ".zip", ".tar", ".gz", ".rar",
    ".db", ".sqlite", ".sqlite3",
    ".pyc", ".pyo",
    ".log",
}


class FileScanner:
    """
    Scanner aligné ForgeCode :
    - ignore dossiers inutiles
    - ignore fichiers binaires / images / archives
    - ignore fichiers cachés
    - renvoie des chemins relatifs propres
    """

    def scan(self, root: str):
        paths = []

        for r, dirs, files in os.walk(root, topdown=True):
            # 1. Filtrer les dossiers ignorés
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]

            for f in files:
                # 2. Ignorer fichiers cachés
                if f.startswith("."):
                    continue

                # 3. Ignorer extensions non pertinentes
                ext = os.path.splitext(f)[1].lower()
                if ext in IGNORE_EXT:
                    continue

                # 4. Construire chemin relatif
                full_path = os.path.join(r, f)
                rel_path = os.path.relpath(full_path, root)

                paths.append(rel_path)

        return paths
