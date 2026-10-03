# models/core/__init__.py

"""
API publique du package models.core.

Expose les abstractions stables destinées à l'usage externe :

    - BaseLLM + structures de requête/réponse
    - LLMConfig
    - ToolCall, ToolSchema
    - CallMetrics, MetricsCollector (instrumentation)
    - SamplerSnapshot, VramSampler (mesure VRAM/RAM)

Les éléments internes (ModelManager, ModelLoader, ModelRegistry,
model_factory, config_loader) ne sont PAS exportés ici : ils
restent accessibles via leurs modules respectifs.
"""

from .base import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
    LLMConfig,
    ToolCall,
    ToolSchema,
)
from .metrics import CallMetrics, MetricsCollector
from .vram_sampler import SamplerSnapshot, VramSampler


__all__ = [
    # base
    "BaseLLM",
    "CompletionRequest",
    "CompletionResponse",
    "EmbeddingsRequest",
    "EmbeddingsResponse",
    "LLMConfig",
    "ToolCall",
    "ToolSchema",
    # metrics
    "CallMetrics",
    "MetricsCollector",
    # vram
    "SamplerSnapshot",
    "VramSampler",
]
