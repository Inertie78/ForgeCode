# utils/files/read_markdown.py

from __future__ import annotations
from typing import Dict, Any
from pathlib import Path


class MarkdownLoader:
    """
    Chargeur de fichiers Markdown (.md) pour les prompts des agents.

    Usage :
        loader = MarkdownLoader(base_path="prompts")
        content = loader.load("architect_agent.md")
    """

    def __init__(self, base_path: str = "prompts"):
        self.base_path = Path(base_path)

    def load(self, filename: str) -> Dict[str, Any]:
        """
        Lit un fichier Markdown et renvoie son contenu.
        Retourne un dict standardisé :
        {
            "ok": bool,
            "path": str,
            "content": str,
            "error": str | None
        }
        """
        md_path = self.base_path / filename

        if not md_path.exists():
            return {
                "ok": False,
                "path": str(md_path),
                "content": "",
                "error": f"Markdown file not found: {md_path}",
            }

        try:
            content = md_path.read_text(encoding="utf-8")
            return {
                "ok": True,
                "path": str(md_path),
                "content": content,
                "error": None,
            }
        except Exception as e:
            return {
                "ok": False,
                "path": str(md_path),
                "content": "",
                "error": str(e),
            }
