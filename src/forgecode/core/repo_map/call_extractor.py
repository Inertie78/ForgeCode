# core/repo_map/call_extractor.py

"""CallExtractor — extraction des appels (ast.Call) par symbole.

Stratégie (voir décisions de design) :

- Re-parse le source (n'enrichit pas ``FileAnalysis`` — contrat public).
- Walk l'AST, pour chaque ``FunctionDef``/``AsyncFunctionDef`` (top-level
  ou méthode de classe), collecte les ``ast.Call``.
- Résolution naïve : ``node.func`` → nom simple (``Name``) ou dernier
  segment d'un ``Attribute`` (``foo.bar`` → ``bar``). Pas de résolution
  sémantique.
- Builtins exclus (``print``, ``len``, etc., via le module ``builtins``).
- Ordre déterministe : ``(lineno, caller_name, callee_name)``.

Le call graph produit est un **signal secondaire** : il ne participe pas
au PageRank (qui reste sur les imports), il sert à départager les
fichiers à PageRank égal. Voir ``builder.py`` (étape 2+).
"""

from __future__ import annotations

import ast
import builtins
from typing import Final

from forgecode.core.logger import LoggerManager
from forgecode.core.repo_map.models import CallRef

logger = LoggerManager.get_logger(__name__)


_BUILTIN_NAMES: Final[frozenset[str]] = frozenset(dir(builtins))


def _call_target_name(node: ast.expr) -> str | None:
    """Retourne le nom appelé (dernier segment) ou ``None``.

    - ``foo()`` → ``"foo"``
    - ``obj.bar()`` → ``"bar"``
    - ``a.b.c()`` → ``"c"``
    - ``get_fn()()`` → ``None`` (appel d'un appel, non résolvable)
    """
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


class _CallCollector(ast.NodeVisitor):
    """Collecte les CallRef en parcourant l'AST.

    Le visitor maintient une pile de noms qualifiés (``Cls.method``)
    pour attribuer chaque ``ast.Call`` au symbole appelant.
    """

    # pylint: disable=invalid-name
    # ↑ Les méthodes ``visit_<NodeType>`` sont imposées par ast.NodeVisitor.

    def __init__(self, file_path: str) -> None:
        self._file_path = file_path
        self._stack: list[str] = []
        self.calls: list[CallRef] = []

    # ------------------------------------------------------------------
    # Contexte : classes et fonctions
    # ------------------------------------------------------------------

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._stack.append(node.name)
        self.generic_visit(node)
        self._stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._enter_function(node)
        self.generic_visit(node)
        self._exit_function()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._enter_function(node)
        self.generic_visit(node)
        self._exit_function()

    def _enter_function(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> None:
        self._stack.append(node.name)

    def _exit_function(self) -> None:
        self._stack.pop()

    # ------------------------------------------------------------------
    # Collecte des appels
    # ------------------------------------------------------------------

    def visit_Call(self, node: ast.Call) -> None:
        if not self._stack:
            # Appel hors de toute fonction (ex. au niveau module) :
            # ignoré en v1 (pas de caller attribuable).
            self.generic_visit(node)
            return

        callee = _call_target_name(node.func)
        if callee is not None and callee not in _BUILTIN_NAMES:
            self.calls.append(
                CallRef(
                    caller_file=self._file_path,
                    caller_name=".".join(self._stack),
                    callee_name=callee,
                    lineno=node.lineno,
                )
            )
        self.generic_visit(node)


class CallExtractor:
    """Extrait les références d'appel d'un fichier Python.

    Example:
        >>> ext = CallExtractor()
        >>> ext.extract("def f():\\n    g()\\n", "a.py")
        (CallRef(caller_file='a.py', caller_name='f', callee_name='g', lineno=2),)
    """

    def extract(self, source: str, path: str) -> tuple[CallRef, ...]:
        """Retourne les appels extraits de ``source``.

        Args:
            source: Contenu du fichier.
            path: Chemin relatif du fichier (stocké dans ``CallRef``).

        Returns:
            Tuple trié (lineno, caller_name, callee_name). Vide si le
            fichier n'est pas du Python ou ne parse pas.
        """
        if not path.lower().endswith(".py"):
            logger.debug("CallExtractor: skip non-Python %s", path)
            return ()

        try:
            tree = ast.parse(source, filename=path)
        except SyntaxError as exc:
            logger.warning(
                "CallExtractor: SyntaxError in %s: %s", path, exc.msg
            )
            return ()

        collector = _CallCollector(path)
        collector.visit(tree)

        # Tri déterministe.
        calls = sorted(
            collector.calls,
            key=lambda c: (c.lineno, c.caller_name, c.callee_name),
        )
        logger.debug(
            "CallExtractor: %d call(s) in %s", len(calls), path
        )
        return tuple(calls)


__all__ = ["CallExtractor"]
