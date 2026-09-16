# languages/registry.py

from tree_sitter_languages import get_parser

class LanguageRegistry:
    _cache = {}

    @classmethod
    def get(cls, lang: str):
        if lang not in cls._cache:
            try:
                parser = get_parser(lang)
            except Exception as e:
                raise ValueError(
                    f"Langage Tree‑sitter non supporté ou nom incorrect : '{lang}'"
                ) from e

            cls._cache[lang] = parser

        return cls._cache[lang]
