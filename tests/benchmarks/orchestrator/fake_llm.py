# tests/benchmarks/orchestrator/fake_llm.py

"""
LLM factice pour tester l'orchestrateur sans Ollama (dette #9).

Contrairement à SmartFakeLLM (bench LLM direct), OrchFakeLLM
est conçu pour l'orchestrateur : il retourne des réponses
configurables par rôle, sans détection par marqueurs de prompt
(le rôle est connu par construction via FakeModelManager).
"""

from __future__ import annotations

from typing import Any, AsyncIterator

from forgecode.models.core import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
    LLMConfig,
)


class OrchFakeLLM(BaseLLM):
    """
    LLM factice qui retourne une réponse prédéfinie pour un rôle.

    Attributs :
        role     : rôle de l'agent (planner, coding, reviewer, ...)
        response : réponse retournée à chaque appel complete()
        prompts  : liste des prompts reçus (pour assertions)
    """

    def __init__(self, role: str, response: str) -> None:
        super().__init__(LLMConfig(model_name=f"fake-{role}"))
        self.role = role
        self.response = response
        self.prompts: list[str] = []

    async def embed(
        self, request: EmbeddingsRequest
    ) -> EmbeddingsResponse:
        """Stub : non utilisé dans les tests orchestrateur."""
        raise NotImplementedError(
            "OrchFakeLLM.embed non utilisé dans les tests"
        )

    async def complete(
        self, request: CompletionRequest
    ) -> CompletionResponse:
        self.prompts.append(self._extract_user(request))
        return CompletionResponse(text=self.response)

    async def stream_completion(
        self, request: CompletionRequest
    ) -> AsyncIterator[str]:
        resp = await self.complete(request)
        yield resp.text

    @staticmethod
    def _extract_user(request: CompletionRequest) -> str:
        for msg in request.messages:
            if msg.get("role") == "user":
                return msg.get("content", "")
        return ""


class FakeModelManager:
    """
    ModelManager factice : fournit un OrchFakeLLM par rôle.

    Interface minimale attendue par AgentFactory + LazyLLM :
        - get_current()          → nom du modèle courant
        - get_config_for_role()  → LLMConfig
        - get_by_role()          → BaseLLM (utilisé par LazyLLM)
    """

    def __init__(self, responses_by_role: dict[str, str]) -> None:
        self._responses = responses_by_role
        self._cache: dict[str, OrchFakeLLM] = {}

    def get_current(self) -> str:
        return "fake-current"

    def get_config_for_role(self, role: str) -> LLMConfig:
        return LLMConfig(model_name=f"fake-{role}")

    def get_by_role(self, role: str) -> OrchFakeLLM:
        if role not in self._cache:
            response = self._responses.get(role, "")
            self._cache[role] = OrchFakeLLM(role, response)
        return self._cache[role]

    def get(self, name: str) -> Any:
        # Non utilisé dans les tests orch
        return None

    def get_llm(self, role: str) -> OrchFakeLLM:
        """Alias pour LazyLLM (peut appeler get_by_role ou get_llm)."""
        return self.get_by_role(role)
