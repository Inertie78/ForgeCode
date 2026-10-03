# tools/ast/operations/base.py

"""Base commune : parsing, logger, recherche de nœud fonction."""
from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.utils.code.ast_editor import ASTEditor

def _editor_factory(language: str) -> ASTEditor:
    """Factory remplaçable en test."""
    return ASTEditor(language)


class ASTOperationsBase:
    """Helpers partagés par les mixins d'opérations."""

    def __init__(self, language: str) -> None:
        self.editor = _editor_factory(language)
        self.editor = ASTEditor(language)
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

    def _find_function_node(
        self,
        root: Any,
        code: str,
        name: str,
    ) -> Any | None:
        """Retourne le nœud `function_definition` nommé `name`, ou None."""
        found: list[Any] = []

        def walk(node: Any) -> None:
            if found:
                return
            if node.type == "function_definition":
                name_node = node.child_by_field_name("name")
                if name_node:
                    ident = code[name_node.start_byte:name_node.end_byte]
                    if ident == name:
                        found.append(node)
                        return
            for child in node.children:
                walk(child)

        walk(root)
        return found[0] if found else None

    def _find_function_node_or_raise(
        self,
        code: str,
        name: str,
    ) -> Any:
        """Comme `_find_function_node` mais lève ValueError si absent."""
        tree = self.editor.parse(code)
        node = self._find_function_node(tree.root_node, code, name)
        if node is None:
            raise ValueError(f"Function {name} not found")
        return node
