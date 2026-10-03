# benchmarks/agentic/protocols.py

"""
Protocoles structurels du benchmark agentique.

Décrivent le strict minimum qu'un backend LLM doit exposer pour être
utilisé par roles.py et workflow_llm.py. Permet aux fakes de test de
satisfaire le type sans hériter de BaseLLM.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from forgecode.models.core import CompletionRequest, CompletionResponse, LLMConfig


@runtime_checkable
class LLMProtocol(Protocol):
    """Contrat minimal d'un backend LLM pour le benchmark agentique."""

    config: LLMConfig

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        ...


__all__ = ["LLMProtocol"]
