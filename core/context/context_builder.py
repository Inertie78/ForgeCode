# core/context/context_builder.py

from dataclasses import dataclass


@dataclass
class ContextFile:
    path: str
    score: float
    content: str


class ContextBuilder:
    """
    Construit le contexte final en respectant un budget de tokens.
    - tri par score
    - lecture sécurisée
    - trimming par tokens
    - ignore fichiers vides ou trop longs
    """

    def __init__(self, max_tokens: int, context_ratio: float = 0.6):
        self.max_tokens = max_tokens
        self.context_ratio = context_ratio

    def build(self, scored_files, reader):
        # 1. Tri par score décroissant
        ranked = sorted(scored_files, key=lambda x: -x[1])

        context = []
        token_budget = int(self.max_tokens * self.context_ratio)
        used = 0

        for path, score in ranked:
            # 2. Lecture sécurisée
            content = reader.read(path)

            # 3. Ignorer fichiers vides
            if not content.strip():
                continue

            # 4. Approximation tokens
            approx_tokens = len(content.split())

            # 5. Respect du budget
            if used + approx_tokens > token_budget:
                continue

            # 6. Ajouter au contexte
            context.append(ContextFile(path, score, content))
            used += approx_tokens

        return context
