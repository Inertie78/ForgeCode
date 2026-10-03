# agents/orchestrator/planner_flow/logging.py

"""Helpers de rendu de templates pour les logs du planner."""

from __future__ import annotations

from forgecode.prompts import get_prompt_path
from forgecode.utils.templates.engine import TemplateEngine

tpl = TemplateEngine(
    base_paths=[
        str(get_prompt_path("autonomous")),
        str(get_prompt_path("react")),
        str(get_prompt_path("global")),
    ]
)


def log_template(template_name: str, fallback: str, **kwargs) -> str:
    """Rend un template de log, avec fallback si introuvable."""
    msg = tpl.render(template_name, **kwargs)

    if msg.startswith("[TEMPLATE NOT FOUND"):
        return fallback

    return msg


__all__ = ["tpl", "log_template"]
