# models/core/base.py

from __future__ import annotations

import abc
import asyncio
from typing import Any, AsyncIterator, Dict, List, Optional, Type, TypeVar

from pydantic import BaseModel, Field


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

    # 🆕 Format de réponse (JSON mode Ollama)
    # Valeurs possibles : None (défaut) ou "json"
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

    # ------------------------------------------------------------------ #
    # COMPLETION
    # ------------------------------------------------------------------ #

    @abc.abstractmethod
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        raise NotImplementedError

    @abc.abstractmethod
    async def stream_completion(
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
