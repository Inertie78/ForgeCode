# agents/react/templates.py

from forgecode.prompts import get_prompt_path
from forgecode.utils.templates.engine import TemplateEngine


class ReactTemplateEngine:
    """
    Moteur ReAct aligné ForgeCode :
    - Charge automatiquement prompts/react/*
    - Supporte les templates globaux (REACT_SYSTEM_PROMPT, REACT_STEP_START, etc.)
    - Supporte les templates agents (coding, planner, reviewer, debugger)
    - Fallback agent → global
    """

    def __init__(self, base_paths=None):
        """
        base_paths :
        - si None → chemins par défaut :
            - prompts/react/
            - prompts/agents/<agent>/react/
        """

        default_paths = [
            str(get_prompt_path("react")),   # templates ReAct globaux
            str(get_prompt_path("agents")),  # templates agents
        ]

        if base_paths:
            default_paths.extend(base_paths)

        # TemplateEngine gère le multi‑répertoire
        self.engine = TemplateEngine(base_paths=default_paths)

    # ---------------------------------------------------------
    # Templates globaux ReAct
    # ---------------------------------------------------------

    def tpl(self, key: str, **template_vars) -> str:
        """
        Rendu d’un template ReAct global :
        - REACT_SYSTEM_PROMPT
        - REACT_STEP_START
        - REACT_STEP_END
        - REACT_THOUGHT_LOG
        - REACT_TOOL_LOG
        - REACT_ERROR_LOG
        - REACT_FINISH_LOG
        - REACT_MAX_STEPS
        """
        return self.engine.render(key, **template_vars)

    # ---------------------------------------------------------
    # Templates spécifiques à un agent
    # ---------------------------------------------------------

    def agent_tpl(self, agent_name: str, key: str, **template_vars) -> str:
        """
        Rendu d’un template spécifique à un agent :
        - prompts/agents/<agent_name>/react/<key>.md
        Fallback :
        - prompts/react/<key>.md
        """
        return self.engine.agent(agent_name, key, **template_vars)
