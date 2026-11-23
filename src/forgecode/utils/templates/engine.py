# utils/templates/engine.py

import os
import re


class TemplateEngine:
    """
    Moteur de templates unifié :
    - cache
    - fallback
    - héritage
    - templates agents
    - templates ReAct
    - templates Autonomous
    """

    BLOCK_PATTERN = re.compile(r"^\[([A-Za-z0-9_]+)\]\s*$", re.MULTILINE)

    def __init__(self, base_paths=None):
        self.base_paths = tuple(base_paths) if base_paths else (
            "prompts/react",
            "prompts/autonomous",
            "prompts/agents",
            "prompts",
        )
        # Cache local : (filename) -> contenu ou None.
        # Le cache est porté par l'instance (pas par la classe) pour
        # qu'un ``PromptManager`` avec un ``base_path`` custom ne
        # collisionne pas avec le cache d'une autre instance.
        self._cache: dict[str, str | None] = {}

    # ---------------------------------------------------------
    # Chargement fichier avec cache (par instance)
    # ---------------------------------------------------------
    def _load_file(self, filename: str) -> str | None:
        if filename in self._cache:
            return self._cache[filename]

        for base in self.base_paths:
            path = os.path.join(base, filename)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                self._cache[filename] = content
                return content

        self._cache[filename] = None
        return None

    # ---------------------------------------------------------
    # Extraction des blocs [KEY]
    # ---------------------------------------------------------
    def _parse_blocks(self, content):
        blocks = {}
        matches = list(self.BLOCK_PATTERN.finditer(content))

        for i, match in enumerate(matches):
            key = match.group(1)
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
            blocks[key] = content[start:end].strip()

        return blocks

    # ---------------------------------------------------------
    # Rendu d'un template (bloc ou fichier)
    # ---------------------------------------------------------
    def render(self, name, **template_vars):
        # 1) Essayer un fichier direct
        content = self._load_file(f"{name}.md") or self._load_file(f"{name}.txt")

        # 2) Essayer un bloc dans react_loop.md
        if not content:
            react = self._load_file("react_loop.md")
            if react:
                blocks = self._parse_blocks(react)
                content = blocks.get(name)

        # 3) Fallback
        if not content:
            return f"[TEMPLATE NOT FOUND: {name}]"

        # Remplacement des variables
        for k, v in template_vars.items():
            content = content.replace(f"{{{{{k}}}}}", str(v))

        return content

    # ---------------------------------------------------------
    # Templates agents
    # ---------------------------------------------------------
    def agent(self, agent_name, name, **template_vars):
        # 1) Template agent
        content = self._load_file(f"agents/{agent_name}/{name}.md")
        if content:
            for k, v in template_vars.items():
                content = content.replace(f"{{{{{k}}}}}", str(v))
            return content

        # 2) Fallback global
        return self.render(name, **template_vars)

    def clear_cache(self) -> None:
        """Vide le cache local de l'engine."""
        self._cache.clear()
