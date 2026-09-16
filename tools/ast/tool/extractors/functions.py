# tools/ast/tool/extractors/functions.py

from __future__ import annotations

import re
from typing import Any


_FUNCTION_HEADER = re.compile(
    r'(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)\s*[:]?'
)


# ============================================================================
# HELPERS PURS
# ============================================================================


def _parse_function_header(stripped: str) -> dict[str, Any] | None:
    """Parse l'en-tête d'une fonction. Retourne None si non-fonction."""
    match = _FUNCTION_HEADER.match(stripped)
    if match is None:
        return None

    params = [p.strip() for p in match.group(2).split(",") if p.strip()]
    return {
        "name": match.group(1),
        "params": params,
    }


def _line_indent(line: str) -> int:
    """Retourne le niveau d'indentation d'une ligne."""
    return len(line) - len(line.lstrip())


def _is_blank(line: str) -> bool:
    """Vrai si la ligne est vide ou blanche."""
    return not line.strip()


def _looks_like_function_start(stripped: str) -> bool:
    """
    Vrai si la ligne ressemble au début d'une fonction (sync ou async).

    Supporte :
        - def foo():
        - async def foo():
    """
    return (
        stripped.startswith("def ")
        or stripped.startswith("async def ")
    )


# ============================================================================
# PARSER
# ============================================================================


class _FunctionParser:
    """
    Machine à états qui extrait les fonctions d'un fichier Python.

    États :
        - in_function : actuellement dans une fonction
        - hors fonction : cherche le début d'une nouvelle fonction
    """

    def __init__(self) -> None:
        self.functions: list[dict[str, Any]] = []
        self.in_function: bool = False
        self.current: dict[str, Any] = {}
        self.indent: int = 0
        self.body_lines: list[str] = []

    # ------------------------------------------------------------------
    # TRANSITIONS
    # ------------------------------------------------------------------

    def _start_function(
        self,
        header: dict[str, Any],
        line: str,
        line_num: int,
    ) -> None:
        """Démarre une nouvelle fonction."""
        self.in_function = True
        self.current = {
            **header,
            "line_start": line_num,
            "line_end": line_num,
            "body": [],
        }
        self.indent = _line_indent(line)
        self.body_lines = [line]

    def _close_function(self, end_line: int) -> None:
        """Ferme la fonction courante."""
        self.current["line_end"] = end_line
        self.current["body"] = "\n".join(self.body_lines)
        self.functions.append(self.current)
        self.in_function = False
        self.current = {}
        self.body_lines = []

    def _consume_body_line(self, line: str) -> None:
        """Ajoute une ligne au corps de la fonction courante."""
        self.body_lines.append(line)

    def _check_close(self, line: str, line_num: int) -> bool:
        """
        Vérifie si `line` termine la fonction courante.

        Returns:
            True si la fonction a été fermée.
        """
        if _is_blank(line):
            return False

        if _line_indent(line) > self.indent:
            return False

        self._close_function(line_num - 1)
        return True

    def _try_start(self, stripped: str, line: str, line_num: int) -> bool:
        """
        Essaie de démarrer une nouvelle fonction.

        Returns:
            True si une fonction a démarré.
        """
        if not _looks_like_function_start(stripped):
            return False

        header = _parse_function_header(stripped)
        if header is None:
            return False

        self._start_function(header, line, line_num)
        return True

    # ------------------------------------------------------------------
    # API
    # ------------------------------------------------------------------

    def feed(self, line: str, line_num: int) -> None:
        """Traite une ligne du fichier."""
        stripped = line.strip()

        # 1. Ligne blanche dans une fonction → corps
        if self.in_function and _is_blank(line):
            self._consume_body_line(line)
            return

        # 2. Ligne qui termine la fonction courante
        if self.in_function and self._check_close(line, line_num):
            # Après fermeture, on teste la même ligne pour un nouveau def
            self._try_start(stripped, line, line_num)
            return

        # 3. Début d'une nouvelle fonction (hors fonction)
        if not self.in_function:
            self._try_start(stripped, line, line_num)
            return

        # 4. Ligne normale dans une fonction
        if self.in_function:
            self._consume_body_line(line)

    def finish(self, total_lines: int) -> list[dict[str, Any]]:
        """Finalise le parsing (gère la fonction ouverte à la fin)."""
        if self.in_function and self.current:
            self._close_function(total_lines)
        return self.functions


# ============================================================================
# API PUBLIQUE
# ============================================================================


def _empty_result() -> dict[str, Any]:
    """Retourne un résultat vide."""
    return {
        "success": True,
        "output": [],
        "formatted": "No functions found in file",
        "modified": False,
    }


def _format_functions(
    functions: list[dict[str, Any]],
    target: dict[str, Any],
) -> str:
    """Formate la liste des fonctions pour affichage."""
    lines = [
        f"  📌 {f.get('name', 'unknown')} (line {f.get('line_start', '?')})"
        for f in functions
    ]
    header = f"Functions extracted from {target.get('path', 'file')}:"
    return f"{header}\n" + "\n".join(lines)


def extract_functions(
    content: str,
    target: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrait toutes les fonctions d'un fichier Python.

    Retourne un dict au format des opérations AST.
    """
    parser = _FunctionParser()

    for i, line in enumerate(content.splitlines(), 1):
        parser.feed(line, i)

    functions = parser.finish(len(content.splitlines()))

    if not functions:
        return _empty_result()

    return {
        "success": True,
        "output": functions,
        "formatted": _format_functions(functions, target),
        "modified": False,
    }
