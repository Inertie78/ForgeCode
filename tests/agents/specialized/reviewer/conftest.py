# tests/agents/specialized/reviewer/conftest.py

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest


@dataclass
class FakeCtx:
    user_input: str = ""
    last_result: Any = ""
    last_step: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)
    workspace_root: str = "."


@pytest.fixture
def ctx() -> FakeCtx:
    return FakeCtx()
