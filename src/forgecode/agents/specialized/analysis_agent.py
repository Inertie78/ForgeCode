# agents/specialized/analysis_agent.py

from __future__ import annotations

from typing import Any, Dict

from forgecode.core.config import get_settings
from forgecode.models.core.base import CompletionRequest
from forgecode.utils.json.extract import extract_json
from forgecode.utils.prompts.loader import PromptLoader

from forgecode.agents.core.base_agent import AgentContext, BaseAgent


class AnalysisAgent(BaseAgent):
    """
    Agent responsable exclusivement de l'analyse.

    IMPORTANT :

        AnalysisAgent != PlannerAgent
        AnalysisAgent != ArchitectAgent

    Il ne génère jamais de plan.

    Contrat de sortie :

        {
            "analysis": "..."
        }
    """

    name: str = "AnalysisAgent"
    role: str = "analysis"

    def __init__(
        self,
        llm: Any,
        tools: Any,
        memory: Any,
    ) -> None:
        super().__init__(
            llm,
            tools,
            memory,
        )

        self.settings = get_settings()
        self.prompt_loader = PromptLoader("prompts/autonomous")
        self.system_prompt = self.prompt_loader.load("analysis_agent.md")

    # ==================================================================
    # PROMPT
    # ==================================================================

    @staticmethod
    def _build_user_prompt(
        ctx: AgentContext,
    ) -> str:
        """
        Construit le prompt utilisateur.

        L'AnalysisAgent reçoit explicitement l'analyse demandée
        par le step du planner.
        """

        metadata = getattr(
            ctx,
            "metadata",
            None,
        )

        analysis_input = None

        if isinstance(
            metadata,
            dict,
        ):
            analysis_input = metadata.get(
                "analysis_input"
            )

        if not isinstance(
            analysis_input,
            str,
        ):
            analysis_input = getattr(
                ctx,
                "user_input",
                "",
            )

        if not isinstance(
            analysis_input,
            str,
        ):
            analysis_input = str(
                analysis_input
            )

        return (
            "Analyze the following request.\n\n"
            "Analysis request:\n"
            f"{analysis_input}\n\n"
            "Return ONLY a JSON object with exactly "
            "one field named 'analysis'.\n"
            "The value of 'analysis' must be a concise "
            "and actionable textual analysis.\n\n"
            "IMPORTANT:\n"
            "- Do NOT generate a plan.\n"
            "- Do NOT generate steps.\n"
            "- Do NOT generate a goal field.\n"
            "- Do NOT generate tools.\n"
            "- Do NOT generate EDIT steps.\n"
            "- Do NOT generate AST steps.\n"
            "- Do NOT generate JSON fields other than "
            "'analysis'.\n"
            "- The 'analysis' field MUST contain a string.\n"
            "- If you are unsure, write a brief analysis of what you understand.\n"
        )

    # ==================================================================
    # REQUEST
    # ==================================================================

    def _build_request(
        self,
        user_prompt: str,
    ) -> CompletionRequest:
        """
        Construit la requête LLM.
        """

        return CompletionRequest(
            system_prompt=self.system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": user_prompt,
                }
            ],
            config=self.llm.config,
        )

    # ==================================================================
    # NORMALIZATION
    # ==================================================================

    @staticmethod
    def _empty_analysis() -> Dict[str, str]:
        """
        Retourne une analyse vide sûre.
        """

        return {
            "analysis": ""
        }

    @staticmethod
    def _first_long_string(
        parsed: Dict[str, Any],
        min_len: int = 10,
    ) -> tuple[str, str] | None:
        """
        Retourne (key, value) de la première string > min_len dans parsed.

        Utilisé comme fallback quand le champ 'analysis' est absent
        ou que le LLM a tenté de générer un plan.
        """
        for key, value in parsed.items():
            if isinstance(value, str) and len(value) > min_len:
                return key, value
        return None

    @staticmethod
    def _try_recover_from_text(text: str) -> Dict[str, str] | None:
        """
        Tentative de récupération par regex quand le JSON est invalide.

        Retourne None si rien n'est trouvé.
        """
        if "analysis" not in text.lower():
            return None

        import re

        match = re.search(r'"analysis"\s*:\s*"([^"]*)"', text)
        if not match:
            return None

        return {"analysis": match.group(1)}

    def _extract_from_plan(
        self,
        parsed: Dict[str, Any],
    ) -> Dict[str, str]:
        """
        Le LLM a tenté de générer un plan (goal/steps).

        On tente de récupérer une analyse à défaut.
        """
        if "analysis" in parsed:
            return {"analysis": str(parsed["analysis"])}

        found = self._first_long_string(parsed)
        if found is None:
            return self._empty_analysis()

        key, value = found
        return {"analysis": f"Extracted from {key}: {value}"}

    def _normalize_analysis_field(
        self,
        parsed: Dict[str, Any],
    ) -> Dict[str, str]:
        """
        Récupère le champ 'analysis' de parsed, avec fallback.

        Utilisé quand parsed n'est pas un plan mais n'a pas non plus
        de champ 'analysis' valide.
        """
        analysis = parsed.get("analysis")

        if analysis is None:
            self.logger.error("🚨 [ANALYSIS] Missing 'analysis' field")
            found = self._first_long_string(parsed)
            if found is None:
                return self._empty_analysis()
            _, value = found
            return {"analysis": value}

        if not isinstance(analysis, str):
            analysis = str(analysis)

        return {"analysis": analysis}

    def _extract_analysis(
        self,
        text: str,
    ) -> Dict[str, str]:
        """
        Extrait exclusivement le champ 'analysis'.

        Toute structure ressemblant à un plan est rejetée.
        """
        try:
            parsed = extract_json(text)
        except Exception as exc:
            self.logger.error(
                "🚨 [ANALYSIS] Invalid JSON returned by LLM: %s",
                exc,
            )
            recovered = self._try_recover_from_text(text)
            if recovered is not None:
                return recovered
            return self._empty_analysis()

        if not isinstance(parsed, dict):
            self.logger.error("🚨 [ANALYSIS] Result is not a dict")
            return self._empty_analysis()

        # SECURITY / CONTRACT CHECK
        if "goal" in parsed or "steps" in parsed:
            self.logger.error(
                "🚨 [ANALYSIS] LLM attempted to generate a plan"
            )
            return self._extract_from_plan(parsed)

        return self._normalize_analysis_field(parsed)

    # ==================================================================
    # RUN
    # ==================================================================

    async def run(
        self,
        ctx: AgentContext,
    ) -> Dict[str, str]:
        """
        Exécute une analyse.

        Contrat strict :

            {
                "analysis": "..."
            }
        """

        self.logger.info(
            "🔍 [ANALYSIS] Starting analysis"
        )

        if self.llm is None:
            self.logger.warning(
                "⚠️ [ANALYSIS] No LLM available"
            )
            # Retourner une analyse basique basée sur l'input
            user_input = getattr(ctx, "user_input", "")
            if user_input:
                return {"analysis": f"Analysis based on request: {user_input}"}
            return self._empty_analysis()

        user_prompt = self._build_user_prompt(
            ctx
        )

        request = self._build_request(
            user_prompt
        )

        response = await self.llm.complete(
            request
        )

        text = (
            response.text.strip()
            if response is not None
            else ""
        )

        self.logger.debug(
            "🔧 [ANALYSIS RAW] %r",
            text,
        )

        if not text:
            self.logger.warning(
                "⚠️ [ANALYSIS] Empty response"
            )
            # Fallback sur l'input utilisateur
            user_input = getattr(ctx, "user_input", "")
            if user_input:
                return {"analysis": f"Empty response, using user input: {user_input}"}
            return self._empty_analysis()

        result = self._extract_analysis(
            text
        )

        self.logger.debug(
            "🔧 [ANALYSIS] Final result: %r",
            result,
        )

        return result
