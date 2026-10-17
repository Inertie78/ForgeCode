# languages/registry.py

from tree_sitter import Language, Parser

import tree_sitter_python


class LanguageRegistry:
    """Registry of tree-sitter parsers, keyed by language name.

    Uses the official tree-sitter-python grammar wheel (not the
    abandoned tree-sitter-languages package). Only Python is
    supported for now; adding a language means adding a grammar
    package and an entry in _LANGUAGES.
    """

    _cache: dict[str, Parser] = {}

    _LANGUAGES = {
        "python": Language(tree_sitter_python.language()),
    }

    @classmethod
    def get(cls, lang: str) -> Parser:
        if lang not in cls._cache:
            if lang not in cls._LANGUAGES:
                raise ValueError(
                    f"Langage Tree-sitter non supporté ou nom incorrect : '{lang}'"
                )
            parser = Parser(cls._LANGUAGES[lang])
            cls._cache[lang] = parser
        return cls._cache[lang]
