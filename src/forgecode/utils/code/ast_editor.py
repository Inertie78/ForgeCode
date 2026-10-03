# utils/code/ast_editor.py

from __future__ import annotations
from forgecode.languages.registry import LanguageRegistry


class ASTEditor:
    """
    Utilitaire pour manipuler du code via Tree-sitter.
    Fournit :
    - parse(code)
    - find_functions(tree, code)
    - replace_identifier(code, old, new)
    - replace_return_value(code, func_name, new_value)
    """

    def __init__(self, language: str):
        """
        language : nom du langage ("python", "javascript", etc.)
        Compatible avec tree-sitter-languages (précompilé)
        """
        # LanguageRegistry.get(lang) retourne maintenant un parser directement
        self.language = language

        # Récupération du parser
        parser = LanguageRegistry.get(language)

        # Vérification robuste
        if not hasattr(parser, "parse"):
            raise RuntimeError(
                f"Parser invalide pour le langage '{language}'. "
                f"Nom non supporté par tree-sitter-languages."
            )

        self.parser = parser

    # ---------------------------------------------------------
    # Parsing
    # ---------------------------------------------------------
    def parse(self, code: str):
        return self.parser.parse(code.encode("utf-8"))

    # ---------------------------------------------------------
    # Recherche de fonctions
    # ---------------------------------------------------------
    def find_functions(self, tree, code: str):
        """
        Retourne une liste des fonctions trouvées sous forme :
        [
            {"name": "greet", "node": <TreeSitterNode>},
            ...
        ]
        """
        root = tree.root_node
        results = []

        def walk(node):
            if node.type in ("function_definition", "function_declaration", "method_definition"):
                name_node = node.child_by_field_name("name")
                if name_node:
                    name = code[name_node.start_byte:name_node.end_byte]
                    results.append({"name": name, "node": node})

            for child in node.children:
                walk(child)

        walk(root)
        return results

    # ---------------------------------------------------------
    # Remplacement d'identifiants
    # ---------------------------------------------------------
    def replace_identifier(self, code: str, old: str, new: str):
        """
        Remplacement AST-aware des identifiants (évite strings/commentaires).
        """
        tree = self.parse(code)
        root = tree.root_node

        edits = []

        def walk(node):
            if node.type == "identifier":
                ident = code[node.start_byte:node.end_byte]
                if ident == old:
                    edits.append((node.start_byte, node.end_byte, new))
            for c in node.children:
                walk(c)

        walk(root)

        new_code = code
        for start, end, rep in reversed(edits):
            new_code = new_code[:start] + rep + new_code[end:]

        return new_code

    # ---------------------------------------------------------
    # Remplacement de la valeur de retour d'une fonction
    # ---------------------------------------------------------
    def replace_return_value(self, code: str, func_name: str, new_value: str) -> str:
        """
        Remplace la valeur de retour d'une fonction donnée.
        new_value doit être du code valide.
        """
        tree = self.parse(code)

        target = None
        for fn in self.find_functions(tree, code):
            if fn["name"] == func_name:
                target = fn["node"]
                break

        if not target:
            return code

        return_node = None
        for child in target.children:
            if child.type in ("block", "statement_block"):
                for stmt in child.children:
                    if stmt.type == "return_statement":
                        return_node = stmt
                        break

        if not return_node:
            return code

        value_node = return_node.child_by_field_name("value")
        if not value_node:
            return code

        start = value_node.start_byte
        end = value_node.end_byte

        return code[:start] + new_value + code[end:]
