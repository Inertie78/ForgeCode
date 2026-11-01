# utils/prompts/__init__.py

"""Prompt utilities for ForgeCode.

:class:`PromptManager` is the recommended entry point.
:class:`PromptLoader` is kept for backward compatibility.
"""

from forgecode.utils.prompts.loader import PromptLoader
from forgecode.utils.prompts.manager import PromptManager

__all__ = ["PromptManager", "PromptLoader"]
