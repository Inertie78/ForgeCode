# tools/ast/operations.py

from __future__ import annotations

from typing import Any, Dict, Tuple

from utils.code.ast_editor import ASTEditor
from core.logger import LoggerManager

class ASTOperations:
    """
    Opérations de haut niveau sur l'AST
    (rename, delete, insert, replace, imports, return, assignments).
    """

    def __init__(self, language: str):
        self.editor = ASTEditor(language)
        self.logger = LoggerManager.get_logger(self.__class__.__name__)
    # ------------------------------
    # RENAME SYMBOL
    # ------------------------------
    def rename_symbol(
        self,
        code: str,
        target: Dict[str, Any],
    ) -> Tuple[str, str]:
        old = target.get("symbol")
        new = target.get("new_name")
        if not old or not new:
            raise ValueError(
                "rename_symbol requires target.symbol and target.new_name"
            )

        new_code = self.editor.replace_identifier(code, old, new)
        return new_code, f"Renamed symbol {old} -> {new}"

    # ------------------------------
    # RENAME FUNCTION
    # ------------------------------
    def rename_function(
        self,
        code: str,
        target: Dict[str, Any],
    ) -> Tuple[str, str]:
        old = target.get("function") or target.get("name")
        new = target.get("new_name")
        if not old or not new:
            raise ValueError(
                "rename_function requires target.function/name "
                "and target.new_name"
            )

        new_code = self.editor.replace_identifier(code, old, new)
        return new_code, f"Renamed function {old} -> {new}"

    # ------------------------------
    # DELETE FUNCTION
    # ------------------------------
    def delete_function(
        self,
        code: str,
        target: Dict[str, Any],
    ) -> Tuple[str, str]:
        name = target.get("function") or target.get("name")
        if not name:
            raise ValueError(
                "delete_function requires target.function or target.name"
            )

        tree = self.editor.parse(code)
        root = tree.root_node

        func_node = self._find_function_node(root, code, name)
        if not func_node:
            raise ValueError(f"Function {name} not found")

        start = func_node.start_byte
        end = func_node.end_byte

        new_code = code[:start] + code[end:]
        return new_code, f"Deleted function {name}"

    # ------------------------------
    # INSERT AFTER SYMBOL
    # ------------------------------
    def insert_after(
        self,
        code: str,
        target: Dict[str, Any],
        snippet: str,
    ) -> Tuple[str, str]:
        symbol = target.get("symbol")
        if not symbol:
            raise ValueError("insert_after requires target.symbol")

        idx = code.find(symbol)
        if idx == -1:
            raise ValueError(f"Symbol '{symbol}' not found")

        line_end = code.find("\n", idx)
        if line_end == -1:
            line_end = len(code)

        insertion_point = line_end + 1
        new_code = (
            code[:insertion_point]
            + snippet
            + "\n"
            + code[insertion_point:]
        )

        return new_code, f"Inserted code after symbol '{symbol}'"

    # ------------------------------
    # INSERT CODE
    # ------------------------------
    def insert_code(
        self,
        code: str,
        target: Dict[str, Any],
        snippet: str,
    ) -> Tuple[str, str]:
        position = target.get("position", "bottom")
        func_name = target.get("function")

        if position == "top":
            return (
                snippet + "\n\n" + code,
                "Inserted code at top of file",
            )

        if position == "bottom":
            return (
                code.rstrip() + "\n\n" + snippet + "\n",
                "Inserted code at bottom of file",
            )

        if position == "after_function" and func_name:
            tree = self.editor.parse(code)
            root = tree.root_node

            func_node = self._find_function_node(
                root,
                code,
                func_name,
            )
            if not func_node:
                raise ValueError(f"Function {func_name} not found")

            insert_pos = func_node.end_byte
            new_code = (
                code[:insert_pos]
                + "\n\n"
                + snippet
                + code[insert_pos:]
            )
            return (
                new_code,
                f"Inserted code after function {func_name}",
            )

        raise ValueError(
            "Unsupported insert_code target configuration"
        )

    # ------------------------------
    # REPLACE FUNCTION BODY - CORRIGÉ
    # ------------------------------
    def replace_function_body(
        self,
        code: str,
        target: Dict[str, Any],
        body: str,
    ) -> Tuple[str, str]:
        name = target.get("function") or target.get("name")
        if not name:
            raise ValueError(
                "replace_function_body requires target.function"
            )

        tree = self.editor.parse(code)
        root = tree.root_node

        func_node = self._find_function_node(root, code, name)
        if not func_node:
            raise ValueError(f"Function {name} not found")

        body_node = func_node.child_by_field_name("body")
        if not body_node:
            raise ValueError(f"Function {name} has no body node")

        start = body_node.start_byte
        end = body_node.end_byte
        line_start = code.rfind("\n", 0, start) + 1

        # --- CORRECTION : Indentation fixe de 4 espaces ---
        # Évite la double indentation et les problèmes de détection
        indent = "    "

        # --- LOGS ---
        self.logger.debug(
            "[replace_function_body] 🔧 indent utilisé = %r",
            indent,
        )

        # --- Indenter le body ---
        indented_lines = []
        for line in body.splitlines():
            if line.strip():
                indented_lines.append(indent + line)
            else:
                indented_lines.append("")

        self.logger.debug(
            "🔧 [replace_function_body] indented_lines = %s",
            indented_lines,
        )

        # --- Construire new_body ---
        if not indented_lines:
            # Si le body est vide, supprimer le corps
            new_code = code[:start] + code[end:]
            return new_code, f"Removed body of function {name}"

        if len(indented_lines) == 1:
            # Une seule ligne : pas de saut avant, un saut après
            new_body = indented_lines[0] + "\n"
        else:
            # Plusieurs lignes : saut avant, entre chaque ligne, et après
            new_body = "\n" + "\n".join(indented_lines) + "\n"

        self.logger.debug(
            "🔧 [replace_function_body] new_body = %r",
            new_body,
        )

        new_code = code[:line_start] + new_body + code[end:]

        return new_code, f"Replaced body of function {name}"

    # ------------------------------
    # REPLACE RETURN VALUE
    # ------------------------------
    def replace_return_value(
        self,
        code: str,
        target: Dict[str, Any],
    ) -> Tuple[str, str]:
        func = target.get("function")
        new_value = target.get("new_return")
        if not func or new_value is None:
            raise ValueError(
                "replace_return_value requires target.function "
                "and target.new_return"
            )

        new_code = self.editor.replace_return_value(
            code,
            func,
            new_value,
        )
        return new_code, f"Updated return value of {func}"

    # ------------------------------
    # INSERT IMPORT
    # ------------------------------
    def insert_import(
        self,
        code: str,
        target: Dict[str, Any],
    ) -> Tuple[str, str]:
        module = target.get("module")
        if not module:
            raise ValueError("insert_import requires target.module")

        new_code = f"import {module}\n" + code
        return new_code, f"Inserted import {module}"

    # ------------------------------
    # REMOVE IMPORT
    # ------------------------------
    def remove_import(
        self,
        code: str,
        target: Dict[str, Any],
    ) -> Tuple[str, str]:
        module = target.get("module")
        if not module:
            raise ValueError("remove_import requires target.module")

        lines = code.splitlines()
        new_lines = [
            line
            for line in lines
            if not line.strip().startswith(f"import {module}")
        ]
        new_code = "\n".join(new_lines)

        return new_code, f"Removed import {module}"

    # ------------------------------
    # REPLACE ASSIGNMENT
    # ------------------------------
    def replace_assignment(
        self,
        code: str,
        target: Dict[str, Any],
    ) -> Tuple[str, str]:
        var = target.get("variable")
        new_value = target.get("new_value")
        if not var or new_value is None:
            raise ValueError(
                "replace_assignment requires target.variable "
                "and target.new_value"
            )

        new_code = code.replace(
            f"{var} =",
            f"{var} = {new_value}  # updated",
        )
        return new_code, f"Updated assignment of {var}"

    # ------------------------------
    # Helpers
    # ------------------------------
    def _find_function_node(
        self,
        root,
        code: str,
        name: str,
    ):
        func_node = None

        def walk(node):
            nonlocal func_node

            if node.type == "function_definition":
                name_node = node.child_by_field_name("name")
                if name_node:
                    ident = code[
                        name_node.start_byte:name_node.end_byte
                    ]
                    if ident == name:
                        func_node = node
                        return

            for child in node.children:
                if func_node is not None:
                    return
                walk(child)

        walk(root)
        return func_node
