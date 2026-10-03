# tools/ast/operations/replace.py

"""Opérations de remplacement."""
from __future__ import annotations

import ast
import textwrap

from typing import Any

from .base import ASTOperationsBase


class ReplaceMixin(ASTOperationsBase):
    """replace_function_body, replace_return_value, replace_assignment."""

    def replace_function_body(
        self,
        code: str,
        target: dict[str, Any],
        body: str,
    ) -> tuple[str, str]:
        name = target.get("function") or target.get("name")
        if not name:
            raise ValueError("replace_function_body requires target.function")

        # Refuser les corps qui contiennent une définition de classe
        # ou de fonction au niveau racine : ce n'est pas un corps
        # de fonction, c'est un nœud complet.
        self._validate_body_is_a_body(body, name)

        func_node = self._find_function_node_or_raise(code, name)
        body_node = func_node.child_by_field_name("body")
        if not body_node:
            raise ValueError(f"Function {name} has no body node")

        start = body_node.start_byte
        end = body_node.end_byte
        line_start = code.rfind("\n", 0, start) + 1

        indent = "    "  # 4 espaces fixes
        indented = [indent + ln if ln.strip() else "" for ln in body.splitlines()]

        if not indented:
            return code[:start] + code[end:], f"Removed body of function {name}"

        if len(indented) == 1:
            new_body = indented[0] + "\n"
        else:
            new_body = "\n" + "\n".join(indented) + "\n"

        return code[:line_start] + new_body + code[end:], f"Replaced body of function {name}"

    @staticmethod
    def _validate_body_is_a_body(body: str, function_name: str) -> None:
        """
        Vérifie que `body` est bien un corps de fonction, pas un
        nœud complet (classe ou fonction).

        Raises:
            ValueError si `body` contient une définition au niveau racine.
        """
        # Désindenter pour analyser la structure réelle
        dedented = textwrap.dedent(body)

        try:
            tree = ast.parse(dedented)
        except SyntaxError as exc:
            raise ValueError(
                f"new_body for function '{function_name}' is not valid Python: {exc}"
            ) from exc

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                raise ValueError(
                    f"new_body for function '{function_name}' contains "
                    f"a class definition ('{node.name}'). "
                    f"replace_body expects a function body (statements), "
                    f"not a class. Use 'replace_function' or 'replace_node' instead."
                )
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                raise ValueError(
                    f"new_body for function '{function_name}' contains "
                    f"a function definition ('{node.name}'). "
                    f"replace_body expects a function body (statements), "
                    f"not a nested function. "
                    f"Use 'replace_function' or 'replace_node' instead."
                )

    def replace_return_value(
        self,
        code: str,
        target: dict[str, Any],
    ) -> tuple[str, str]:
        func = target.get("function")
        new_value = target.get("new_return")
        if not func or new_value is None:
            raise ValueError(
                "replace_return_value requires target.function and target.new_return"
            )
        return (
            self.editor.replace_return_value(code, func, new_value),
            f"Updated return value of {func}",
        )

    def replace_assignment(
        self,
        code: str,
        target: dict[str, Any],
    ) -> tuple[str, str]:
        var = target.get("variable")
        new_value = target.get("new_value")
        if not var or new_value is None:
            raise ValueError(
                "replace_assignment requires target.variable and target.new_value"
            )
        new_code = code.replace(f"{var} =", f"{var} = {new_value}  # updated")
        return new_code, f"Updated assignment of {var}"
