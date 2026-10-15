# tests/tools/patch/generate_patch_from_instructions/conftest.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

# pylint: disable=redefined-outer-name  # fixtures pytest

@dataclass
class FakeResponse:
    text: str


class FakeLLM:
    def __init__(self, response_text: str = "", exception: Exception | None = None):
        self._response_text = response_text
        self._exception = exception
        self.calls: list[dict[str, Any]] = []

    def build_request(self, **kwargs):
        self.calls.append(kwargs)
        return {"kwargs": kwargs}

    async def complete(self, req):
        if self._exception:
            raise self._exception
        return FakeResponse(text=self._response_text)


class FakeModel:
    def __init__(self, role: str = "", name: str = "fake"):
        self.role = role
        self.name = name
        self.model_name = name


class FakeModelManager:
    def __init__(self, models: dict[str, Any] | None = None):
        self.models = models or {}

    def get_by_role(self, role: str):
        for model in self.models.values():
            if getattr(model, "role", None) == role:
                return model
        return None

    def get_current(self):
        return next(iter(self.models), None)

    def get(self, name: str):
        return self.models.get(name)


class FakeSandbox:
    def __init__(self, root: str):
        self.root = root

    def resolve(self, path: str) -> str:
        from pathlib import Path
        return str((Path(self.root) / path).resolve())


class FakeContext:
    def __init__(self, model_manager=None, sandbox=None):
        self.model_manager = model_manager
        self._sandbox = sandbox

    def get_sandbox(self):
        return self._sandbox


@pytest.fixture
def workspace(tmp_path):
    ws = tmp_path / "workspace"
    ws.mkdir()
    return ws


@pytest.fixture
def sandbox(workspace):
    return FakeSandbox(str(workspace))


@pytest.fixture
def context(sandbox):
    return FakeContext(sandbox=sandbox)
