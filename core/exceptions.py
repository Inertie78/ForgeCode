# core/exceptions.py

from __future__ import annotations


class ForgeCodeError(Exception):
    """Base exception for all ForgeCode-related errors."""


class ToolExecutionError(ForgeCodeError):
    """Raised when a tool fails to execute correctly."""


class SandboxError(ForgeCodeError):
    """Raised when a sandbox or security violation occurs."""


class ContextError(ForgeCodeError):
    """Raised when there is an issue with context construction or usage."""


class LLMError(ForgeCodeError):
    """Raised when an LLM backend fails or returns an invalid response."""


class ForgeMemoryError(ForgeCodeError):
    """Raised when memory (short-term or long-term) operations fail."""
