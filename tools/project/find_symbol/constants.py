# tools/project/find_symbol/constants.py

from __future__ import annotations

# Patterns de recherche par langage
PATTERNS: dict[str, dict[str, str]] = {
    "python": {
        "function": r"^\s*def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(",
        "class": r"^\s*class\s+([a-zA-Z_][a-zA-Z0-9_]*)",
        "variable": r"^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*=",
        "method": r"^\s*def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(self",
    },
    "javascript": {
        "function": r"^\s*function\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(",
        "class": r"^\s*class\s+([a-zA-Z_][a-zA-Z0-9_]*)",
        "variable": r"^\s*(const|let|var)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=",
        "method": r"^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^)]*\)\s*{",
    },
}

# Extensions de fichiers par langage
LANGUAGE_EXTENSIONS: dict[str, set[str]] = {
    "python": {".py"},
    "javascript": {".js", ".ts", ".jsx", ".tsx"},
}

# Dossiers à ignorer lors du scan
IGNORE_DIRS: frozenset[str] = frozenset({
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
    "target",
})

# Types de symboles disponibles
ALL_SYMBOL_TYPES = "all"
ALL_LANGUAGES = "all"
