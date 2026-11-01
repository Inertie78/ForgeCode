# utils/prompts/loader.py

from __future__ import annotations


from forgecode.prompts import get_prompt_path
from forgecode.utils.files.read_markdown import MarkdownLoader


class PromptLoader:
    """
    Chargeur de prompts pour les agents de ForgeCode.

    Centralise le chargement des prompts pour éviter la duplication
    et faciliter la maintenance.

    .. deprecated::
        Use :class:`forgecode.utils.prompts.PromptManager` instead.
        ``PromptLoader`` remains fully functional and is kept for
        backward compatibility; new code should target
        ``PromptManager``, which composes this loader with
        :class:`TemplateEngine` and :class:`PromptValidator`.

    Usage:
        loader = PromptLoader()
        prompt = loader.load("planner_agent.md")
    """

    def __init__(self, base_path: str | None = None):
        """
        Initialise le chargeur.

        Args:
            base_path: Chemin vers le dossier des prompts
        """
        if base_path is None:
            self.base_path = str(get_prompt_path("autonomous"))
        else:
            self.base_path = base_path
        self._cache: dict[str, str] = {}

    def load(self, filename: str, required: bool = True) -> str:
        """
        Charge un prompt depuis le dossier prompts/.

        Args:
            filename: Nom du fichier (ex: "planner_agent.md")
            required: Si True, lève une exception si le fichier n'existe pas

        Returns:
            Contenu du prompt, ou chaîne vide si non requis et fichier absent
        """
        # Vérifier le cache
        cache_key = f"{self.base_path}/{filename}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        loader = MarkdownLoader(base_path=self.base_path)
        md = loader.load(filename)

        if not md.get("ok"):
            if required:
                raise FileNotFoundError(
                    f"Prompt missing: {self.base_path}/{filename} - "
                    f"{md.get('error', 'Unknown error')}"
                )
            return ""

        content = md.get("content", "")

        # Mettre en cache
        if content:
            self._cache[cache_key] = content

        return content

    def load_with_fallback(self, filename: str, fallback: str) -> str:
        """
        Charge un prompt avec fallback si le fichier n'existe pas.
        """
        try:
            return self.load(filename, required=True)
        except FileNotFoundError:
            return fallback

    def clear_cache(self) -> None:
        """Vide le cache des prompts."""
        self._cache.clear()

    def reload(self, filename: str) -> str:
        """
        Recharge un prompt en ignorant le cache.
        """
        cache_key = f"{self.base_path}/{filename}"
        if cache_key in self._cache:
            del self._cache[cache_key]
        return self.load(filename, required=True)
