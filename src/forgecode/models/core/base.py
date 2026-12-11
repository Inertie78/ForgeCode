# models/core/base.py

from __future__ import annotations

import abc
import asyncio
from typing import (
    TYPE_CHECKING,
    Any,
    AsyncIterator,
    Dict,
    List,
    Optional,
    Type,
    TypeVar,
)

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from .metrics import CallMetrics


# ---------------------------------------------------------------------------
# TOOLING STRUCTURES
# ---------------------------------------------------------------------------

class ToolSchema(BaseModel):
    name: str
    description: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    name: str
    arguments: Dict[str, Any]


# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

class LLMConfig(BaseModel):
    model_name: str
    temperature: float = 0.2
    max_tokens: int = 512
    top_p: float = 0.95
    stop: Optional[List[str]] = None

    # Champs communs aux backends
    api_url: Optional[str] = None
    use_gpu: Optional[bool] = None

    # Champs spécifiques llama.cpp
    n_threads: Optional[int] = None
    n_batch: Optional[int] = None
    n_gpu_layers: Optional[int] = None

    # 🆕 D34.3-07 : fenêtre de contexte (propagée à Ollama via options.num_ctx)
    num_ctx: Optional[int] = None

    # 🆕 Format de réponse (JSON mode Ollama)
    response_format: Optional[str] = None

    # Extra
    extra: Dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# REQUESTS / RESPONSES
# ---------------------------------------------------------------------------

class CompletionRequest(BaseModel):
    system_prompt: Optional[str] = None
    messages: List[Dict[str, str]]
    tools: Optional[List[ToolSchema]] = None
    tool_choice: Optional[str] = None
    config: LLMConfig


class CompletionResponse(BaseModel):
    text: str
    tool_calls: List[ToolCall] = Field(default_factory=list)
    raw: Any = None


class EmbeddingsRequest(BaseModel):
    texts: List[str]
    config: LLMConfig


class EmbeddingsResponse(BaseModel):
    embeddings: List[List[float]]
    raw: Any = None


T = TypeVar("T", bound=BaseModel)


# ---------------------------------------------------------------------------
# BASE CLASS
# ---------------------------------------------------------------------------

class BaseLLM(abc.ABC):
    def __init__(self, config: LLMConfig) -> None:
        self.config = config

        # Stats génériques, mises à jour par les backends concrets
        self._stats: Dict[str, int] = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "context_window": config.max_tokens + 2048,
        }

        # Métriques du dernier appel (latence, TTFT, tokens, VRAM, RAM).
        # None tant qu'aucun appel n'a été instrumenté.
        self._metrics: Optional["CallMetrics"] = None

    # ------------------------------------------------------------------ #
    # COMPLETION
    # ------------------------------------------------------------------ #

    @abc.abstractmethod
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        raise NotImplementedError

    @abc.abstractmethod
    def stream_completion(
        self, request: CompletionRequest
    ) -> AsyncIterator[str]:
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # EMBEDDINGS
    # ------------------------------------------------------------------ #

    @abc.abstractmethod
    async def embed(self, request: EmbeddingsRequest) -> EmbeddingsResponse:
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    # STRUCTURED OUTPUTS
    # ------------------------------------------------------------------ #

    async def parse_structured(
        self, response: CompletionResponse, model: Type[T]
    ) -> T:
        import json

        try:
            data = json.loads(response.text)
            return model.model_validate(data)
        except Exception as exc:
            raise ValueError(
                f"Failed to parse structured output: {exc}\nRaw text: {response.text}"
            ) from exc

    async def call_tools(self, response: CompletionResponse) -> Dict[str, Any]:
        return {
            "tool_calls": [tc.model_dump() for tc in response.tool_calls],
            "raw": response.raw,
        }

    # ------------------------------------------------------------------ #
    # HELPERS
    # ------------------------------------------------------------------ #

    async def _run_in_thread(self, func, *args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            None,
            lambda: func(*args, **kwargs),
        )

    # ------------------------------------------------------------------ #
    # REQUEST BUILDER
    # ------------------------------------------------------------------ #

    def build_request(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        tools=None,
        tool_choice=None,
    ) -> CompletionRequest:
        return CompletionRequest(
            system_prompt=system_prompt,
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
            config=self.config,
        )

    # ------------------------------------------------------------------ #
    # STATS
    # ------------------------------------------------------------------ #

    def get_stats(self) -> Dict[str, int]:
        return self._stats

    # ------------------------------------------------------------------ #
    # METRICS (latence, TTFT, tokens, VRAM, RAM)
    # ------------------------------------------------------------------ #

    def get_metrics(self) -> Optional["CallMetrics"]:
        """
        Retourne les métriques du dernier appel, ou None si aucun
        appel n'a encore été instrumenté.
        """
        return self._metrics

    def set_metrics(self, metrics: "CallMetrics") -> None:
        """
        Enregistre les métriques d'un appel.

        Appelé par les backends concrets (OllamaLLM, LlamaCppLLM)
        à la fin de complete() et stream_completion().
        """
        self._metrics = metrics

    def clear_metrics(self) -> None:
        """
        Remet les métriques à None.

        Utile dans les tests ou avant un nouveau run.
        """
        self._metrics = None

    def metrics_to_dict(self) -> Optional[Dict[str, Any]]:
        """
        Retourne les métriques sous forme de dict, ou None.

        Confort pour les logs / rapports de benchmark.
        """
        if self._metrics is None:
            return None
        return self._metrics.to_dict()
