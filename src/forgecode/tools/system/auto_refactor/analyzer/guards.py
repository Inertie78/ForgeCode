# tools/system/auto_refactor/analyzer/guards.py

"""Détection du pattern "guards + corps" (v1)."""

from __future__ import annotations

import ast
from typing import Optional

from .models import Guard


def _is_docstring(node: ast.stmt) -> bool:
    """Détecte une docstring (Expr avec Str constant)."""
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _is_guard(node: ast.stmt) -> Optional[Guard]:
    """
    Détecte si un node est un "guard".

    Un guard = `if <cond>: return <val>` (return seul, sur une ligne).

    Accepte aussi :
        if <cond>:
            return <val>

    Refuse :
        if <cond>:
            return <val>
            stmt_after   ← pas un guard (plus d'un statement)

        if <cond>:
            x = 1
            return <val> ← pas un guard (setup dans le corps)

    Returns:
        Guard si c'est un guard valide, None sinon.
    """
    if not isinstance(node, ast.If):
        return None

    if len(node.body) != 1:
        return None

    if not isinstance(node.body[0], ast.Return):
        return None

    if node.orelse:
        return None

    return Guard(
        test_src=ast.unparse(node.test),
        return_src=(
            ast.unparse(node.body[0].value)
            if node.body[0].value
            else "None"
        ),
        lineno=node.lineno,
    )


def _is_setup_statement(stmt: ast.stmt) -> bool:
    """
    Détecte un "setup statement" : assignation simple ou unpacking.

    Note (dette #29-bis) : on accepte les setups AVANT le 1er guard,
    mais on ne les absorbe PAS au milieu des guards.
    """
    return isinstance(stmt, (ast.Assign, ast.AnnAssign))


def _detect_guard_block(
    body: list[ast.stmt],
) -> tuple[list[Guard], int]:
    """
    Détecte le bloc de guards consécutifs au début du body.

    Algorithme :
        1. Sauter les docstrings en tête.
        2. Accepter UN setup optionnel avant le 1er guard.
        3. Accepter les guards consécutifs.
        4. S'arrêter au 1er non-guard après le 1er guard.

    Returns:
        (guards, consumed)
    """
    guards: list[Guard] = []
    consumed = 0

    for stmt in body:
        if _is_docstring(stmt) and not guards:
            consumed += 1
            continue

        guard = _is_guard(stmt)
        if guard is not None:
            guards.append(guard)
            consumed += 1
            continue

        if _is_setup_statement(stmt) and not guards:
            consumed += 1
            continue

        break

    return guards, consumed
