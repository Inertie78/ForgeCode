# tests/agents/specialized/planner/conftest.py

"""
Fixtures partagées pour les tests du planner.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.models.core.base import LLMConfig


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_logger() -> MagicMock:
    """Logger mocké."""
    logger = MagicMock()
    logger.debug = MagicMock()
    logger.info = MagicMock()
    logger.warning = MagicMock()
    logger.error = MagicMock()
    return logger


# ---------------------------------------------------------------------------
# CONTEXT
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_ctx() -> MagicMock:
    """AgentContext mocké."""
    ctx = MagicMock()
    ctx.user_input = "test request"
    ctx.data = {}
    ctx.orchestrator = None
    return ctx


# ---------------------------------------------------------------------------
# CONTEXT MANAGER
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_context_manager() -> MagicMock:
    """ContextManager mocké."""
    cm = MagicMock()
    cm.build_context = AsyncMock(return_value=[
        {"path": "a.py", "score": 0.95},
        {"path": "b.py", "score": 0.85},
    ])
    return cm


# ---------------------------------------------------------------------------
# LLM CONFIG (VRAI objet Pydantic)
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_llm_config() -> LLMConfig:
    """Vraie configuration LLM pour les tests."""
    return LLMConfig(
        model_name="test-model",
        temperature=0.0,
        max_tokens=100,
        top_p=1.0,
    )


# ---------------------------------------------------------------------------
# LLM
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_llm(mock_llm_config) -> MagicMock:
    """LLM mocké avec VRAI LLMConfig."""
    llm = MagicMock()
    llm.config = mock_llm_config  # 👈 VRAI LLMConfig
    llm.complete = AsyncMock()

    response = MagicMock()
    response.text = '{"goal": "test", "steps": [{"type": "finish"}]}'
    llm.complete.return_value = response

    return llm
