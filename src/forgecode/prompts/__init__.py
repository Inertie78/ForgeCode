# prompts/__init__.py

"""
Prompts package (system prompts, role prompts, templates).
"""

from pathlib import Path

# Chemin absolu du dossier prompts/ (calculé depuis ce fichier)
_PROMPTS_ROOT = Path(__file__).resolve().parent


def get_prompts_root() -> Path:
    """Retourne le chemin absolu du dossier prompts/ du package."""
    return _PROMPTS_ROOT


def get_prompt_path(*parts: str) -> Path:
    """Retourne un chemin absolu dans prompts/."""
    return _PROMPTS_ROOT.joinpath(*parts)
