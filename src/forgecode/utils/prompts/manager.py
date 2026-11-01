# utils/prompts/manager.py

"""Unified prompt manager for ForgeCode.

Composes :class:`PromptLoader`, :class:`TemplateEngine` and
:class:`PromptValidator` into a single entry point for agents.

This module does not reimplement any of the underlying components;
it delegates to them.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.prompt_validator import PromptValidator
from forgecode.prompts import get_prompt_path
from forgecode.utils.prompts.loader import PromptLoader
from forgecode.utils.templates.engine import TemplateEngine


_SUBDIRS = frozenset({"autonomous", "global", "react", "agents"})


def _validator_root_from(base_path: str) -> str:
    """Derive the ``prompts/`` root from a loader ``base_path``.

    The default loader ``base_path`` points to a subdirectory such as
    ``<...>/prompts/autonomous``. The validator expects the parent
    ``prompts/`` root so that ``validate_all`` can walk every prompt.

    Args:
        base_path: Directory used by the loader.

    Returns:
        The ``prompts/`` root when ``base_path`` ends with a known
        prompt subdirectory, ``base_path`` unchanged otherwise.
    """
    path = Path(base_path)
    if path.name in _SUBDIRS:
        return str(path.parent)
    return str(path)


class PromptManager:
    """Single entry point for loading, rendering and validating prompts.

    The manager composes three collaborators:

    * :class:`PromptLoader` for loading markdown prompt files,
    * :class:`TemplateEngine` for rendering templates and agent blocks,
    * :class:`PromptValidator` for structural validation.

    Each collaborator can be injected via keyword arguments, which
    keeps the manager testable without monkey-patching and makes it
    easy to swap implementations later.
    """

    def __init__(
        self,
        base_path: str | None = None,
        *,
        loader: PromptLoader | None = None,
        template_engine: TemplateEngine | None = None,
        validator: PromptValidator | None = None,
    ) -> None:
        """Build a manager with optional collaborator injection.

        Args:
            base_path: Directory used by the loader. Defaults to the
                ``autonomous`` prompts directory.
            loader: Optional pre-built :class:`PromptLoader`.
            template_engine: Optional pre-built :class:`TemplateEngine`.
            validator: Optional pre-built :class:`PromptValidator`.
                When omitted, its root is derived from ``base_path``.
        """
        if base_path is None:
            base_path = str(get_prompt_path("autonomous"))
        self.base_path = base_path

        self._loader = (
            loader if loader is not None else PromptLoader(base_path=self.base_path)
        )
        self._engine = (
            template_engine if template_engine is not None else TemplateEngine()
        )
        if validator is not None:
            self._validator = validator
        else:
            self._validator = PromptValidator(
                base_path=_validator_root_from(self.base_path)
            )

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load(self, name: str, required: bool = True) -> str:
        """Load a prompt by name.

        Args:
            name: File name of the prompt (e.g. ``"planner_agent.md"``).
            required: When ``True`` and the file is missing, raises
                :class:`FileNotFoundError`. Otherwise returns ``""``.

        Returns:
            The prompt content, or ``""`` if ``required`` is ``False``
            and the file is missing.
        """
        return self._loader.load(name, required=required)

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def render(self, name: str, **variables: Any) -> str:
        """Render a template with the given variables.

        Args:
            name: Template name (file base name or block key).
            **variables: Variables injected as ``{{KEY}}`` placeholders.

        Returns:
            The rendered template, or a ``[TEMPLATE NOT FOUND: ...]``
            marker when the template is missing.
        """
        return self._engine.render(name, **variables)

    def agent(self, agent_name: str, key: str, **variables: Any) -> str:
        """Render an agent-specific template with fallback.

        Args:
            agent_name: Name of the agent (e.g. ``"planner"``).
            key: Block or template name inside the agent directory.
            **variables: Variables injected as ``{{KEY}}`` placeholders.

        Returns:
            The rendered agent template, or the global fallback.
        """
        return self._engine.agent(agent_name, key, **variables)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_all(self) -> dict[str, Any]:
        """Validate every markdown prompt under the ``prompts/`` root.

        Returns:
            A mapping ``{relative_path: {ok, errors, vars, blocks}}``
            produced by :class:`PromptValidator`.
        """
        return self._validator.validate_all()

    # ------------------------------------------------------------------
    # Cache
    # ------------------------------------------------------------------

    def clear_cache(self) -> None:
        """Clear the loader cache so prompts are re-read on next load."""
        self._loader.clear_cache()
