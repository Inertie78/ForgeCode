# core/context/__init__.py
"""Context engine — scan → score → read → build.

Public API:
- ContextManager: high-level orchestrator (scan + score + build)
- ContextBuilder: low-level token-budgeted builder
- ContextBundle: build result with manifest
- ContextFile: a single file in the context
- FileScanner / FileScorer: workspace scanning and scoring
- ContextFileReader: sandboxed file reader
- TokenEstimator / TokenBudget: token accounting
"""

from .context_builder import ContextBuilder, ContextBundle, ContextFile
from .context_manager import ContextManager
from .file_reader import ContextFileReader
from .file_scanner import FileScanner
from .file_scorer import FileScorer
from .tokenizer import (
    HeuristicEstimator,
    TiktokenEstimator,
    TokenBudget,
    TokenEstimator,
    get_default_estimator,
)

from .summarizer import (
    ClassSummary,
    ContextSummarizer,
    ContextSummary,
    FunctionSummary,
    SummarizerConfig,
    SummarizerFn,
)

__all__ = [
    # Builder / manager
    "ContextBuilder",
    "ContextBundle",
    "ContextFile",
    "ContextManager",
    # IO
    "ContextFileReader",
    "FileScanner",
    "FileScorer",
    # Tokenization
    "TokenEstimator",
    "HeuristicEstimator",
    "TiktokenEstimator",
    "TokenBudget",
    "get_default_estimator",
    # Summarizer
    "ContextSummarizer",
    "ContextSummary",
    "SummarizerConfig",
    "SummarizerFn",
    "ClassSummary",
    "FunctionSummary",
]
