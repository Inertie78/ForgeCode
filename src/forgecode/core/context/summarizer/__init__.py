# core/context/summarizer/__init__.py

"""Hybrid summarizer package.

Public API:
- ContextSummarizer: orchestrator (AST + optional LLM hook)
- ContextSummary / ClassSummary / FunctionSummary: data model
- SummarizerConfig: configuration
- SummarizerFn: type alias for the LLM hook

Sub-modules:
- models: data model + config
- ast_extractor: deterministic AST extraction
- regex_extractor: best-effort regex fallback
- core: ContextSummarizer orchestration + LLM hook + timeout
"""

from .core import ContextSummarizer
from .models import (
    ClassSummary,
    ContextSummary,
    FunctionSummary,
    SummarizerConfig,
    SummarizerFn,
)

__all__ = [
    "ContextSummarizer",
    "ContextSummary",
    "ClassSummary",
    "FunctionSummary",
    "SummarizerConfig",
    "SummarizerFn",
]
