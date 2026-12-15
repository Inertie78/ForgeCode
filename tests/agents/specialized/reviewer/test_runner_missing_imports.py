# tests/agents/specialized/reviewer/test_runner_missing_imports.py

"""Tests d'intégration : veto AST dans run_reviewer."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from forgecode.agents.specialized.reviewer.runner import run_reviewer


@dataclass
class FakeCtx:
    user_input: str = ""
    last_result: Any = ""
    last_step: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)
    workspace_root: str = "."


class FakeLLM:
    """LLM qui ne devrait JAMAIS être appelé si le veto AST fonctionne."""

    def __init__(self) -> None:
        self.called = False

    def build_request(self, **kwargs: Any) -> dict[str, Any]:
        return kwargs

    async def complete(self, req: Any) -> Any:
        self.called = True
        raise AssertionError("LLM should not be called when AST veto fires")


def _write_py(tmp_path: Path, name: str, content: str) -> str:
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return str(p)


@pytest.mark.asyncio
class TestASTRunnerVeto:
    async def test_write_file_missing_import_rejected(
        self, tmp_path: Path
    ) -> None:
        """Bug #1 : write_file avec greet() non importé → veto."""
        path = _write_py(
            tmp_path,
            "cli.py",
            "def main():\n    return greet('x')\n",
        )
        ctx = FakeCtx(
            last_step={
                "type": "edit",
                "tool": "write_file",
                "path": path,
            },
            metadata={"last_tool": "write_file"},
        )
        llm = FakeLLM()

        result = await run_reviewer(
            llm=llm,
            system_prompt="irrelevant",
            ctx=ctx,
        )

        assert result["approve"] is False
        assert any("missing_import" in i for i in result["issues"])
        assert any("greet" in i for i in result["issues"])
        # Le LLM n'a pas été appelé
        assert llm.called is False

    async def test_edit_file_missing_import_rejected(
        self, tmp_path: Path
    ) -> None:
        """Option 2 : edit_file est aussi couvert par le veto."""
        path = _write_py(
            tmp_path,
            "mod.py",
            "def f():\n    return nope()\n",
        )
        ctx = FakeCtx(
            last_step={
                "type": "edit",
                "tool": "edit_file",
                "path": path,
            },
            metadata={"last_tool": "edit_file"},
        )
        llm = FakeLLM()

        result = await run_reviewer(
            llm=llm,
            system_prompt="irrelevant",
            ctx=ctx,
        )

        assert result["approve"] is False
        assert any("nope" in i for i in result["issues"])
        assert llm.called is False

    async def test_write_file_no_missing_import_proceeds(
        self, tmp_path: Path
    ) -> None:
        """write_file sans missing import → pas de veto, logique normale."""
        path = _write_py(
            tmp_path,
            "ok.py",
            "def main():\n    return 1 + 1\n",
        )
        ctx = FakeCtx(
            last_step={
                "type": "edit",
                "tool": "write_file",
                "path": path,
            },
            metadata={"last_tool": "write_file"},
        )
        llm = FakeLLM()

        result = await run_reviewer(
            llm=llm,
            system_prompt="irrelevant",
            ctx=ctx,
        )

        # Pas de veto → le pipeline normal s'exécute (auto-approve ou LLM)
        # On ne teste pas le chemin exact ici (déjà couvert par test_agent.py).
        # On vérifie juste que le veto n'a pas bloqué :
        assert result.get("approve") in (True, False)
        # Note : si auto-approve, llm.called est False
        #        si LLM appelé, llm.called est True
        # Dans les deux cas, pas de missing_import dans les issues
        issues = result.get("issues", [])
        assert not any("missing_import" in i for i in issues)

    async def test_read_file_not_checked(self) -> None:
        """read_file ne déclenche PAS le veto AST."""
        ctx = FakeCtx(
            last_step={"type": "read", "tool": "read_file"},
            metadata={"last_tool": "read_file"},
        )
        llm = FakeLLM()

        result = await run_reviewer(
            llm=llm,
            system_prompt="irrelevant",
            ctx=ctx,
        )

        # Auto-approve (read est dans AUTO_APPROVE_STEP_TYPES)
        assert result == {"approve": True, "issues": []}
