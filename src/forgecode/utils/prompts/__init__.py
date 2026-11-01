# utils/prompts/__init__.py

"""Prompt utilities for ForgeCode.

:class:`PromptManager` is the recommended entry point — it composes
:class:`PromptLoader`, :class:`TemplateEngine` and
:class:`PromptValidator` into a single façade.

:class:`PromptLoader` is deprecated in favor of ``PromptManager`` but
remains fully functional for backward compatibility.

See ``docs/PROMPTS.md`` for the full documentation.
"""

from forgecode.utils.prompts.loader import PromptLoader
from forgecode.utils.prompts.manager import PromptManager

__all__ = ["PromptManager", "PromptLoader"]
