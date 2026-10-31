# tests/agents/orchestrator/test_accumulation_and_plan_completed.py

"""Tests du fix accumulation ``write_file`` / ``edit_file`` + Bug 2.

Organisation :
    A.  EditFileTool       — search/replace ancré, unicité, replace_all.
    A'. EditFileHandler    — mapping step → args.
    B.  BaseEditTool       — cycle de vie de ``last_read_content``
                             (purge + guard ``edit_file`` exige ``read_file``).
    C.  WriteFileTool      — guard ``overwrite_guard``.
    D.  plan_completed     — publication unique (Bug 2).
    E.  e2e                — scénario du bug (msg 2/3/5) rejoué.

Tous les tests sont hermétiques : pas de réseau, pas de LLM, pas de
bus réel. Les sandboxes sont des ``tmp_path`` pytest.
"""

from __future__ import annotations

import json
import logging
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.agents.orchestrator.events.bus import (
    AgentEvent,
    AgentEventBus,
    EventKind,
)
from forgecode.agents.orchestrator.executor.logger._plan import (
    log_complete,
    log_finish,
)
from forgecode.agents.orchestrator.handlers.edit.tools.base import (
    BaseEditTool,
    ValidationError,
)
from forgecode.agents.orchestrator.handlers.edit.tools.edit_file import (
    EditFileHandler,
)
from forgecode.agents.orchestrator.meta_keys import (
    META_LAST_READ_CONTENT,
    META_PLAN_COMPLETED_PUBLISHED,
)
from forgecode.tools.base_tool import ToolResult
from forgecode.tools.system.edit_file import EditFileTool
from forgecode.tools.system.write_file import WriteFileTool


# ============================================================================
# FIXTURES
# ============================================================================


class _FakeSandbox:
    """Sandbox minimale : ``resolve`` mappe un path relatif sous ``root``."""

    def __init__(self, root):
        self.root = root

    def resolve(self, path: str):
        from forgecode.core.exceptions import SandboxError

        target = (self.root / path).resolve()
        root_resolved = self.root.resolve()
        if root_resolved not in target.parents and target != root_resolved:
            raise SandboxError(f"Path escapes sandbox: {path}")
        return target


class _FakeToolContext:
    """Contexte minimal conforme à ``ToolContextProtocol``.

    Le protocole exige trois propriétés : ``sandbox``, ``registry``,
    ``workspace_root``. Seule ``sandbox`` est utilisée par
    ``EditFileTool`` / ``WriteFileTool`` (qui n'appellent que
    ``get_sandbox()``).
    """

    def __init__(self, sandbox, workspace_root=None):
        self._sandbox = sandbox
        self._workspace_root = workspace_root

    @property
    def sandbox(self):
        return self._sandbox

    @property
    def registry(self):
        return None

    @property
    def workspace_root(self):
        return self._workspace_root


class _FakeToolRegistry:
    """Registre de tools minimal pour ``BaseEditTool.run``."""

    def __init__(self, tools: dict[str, Any]):
        self._tools = tools

    def get(self, name: str):
        return self._tools.get(name)


class _FakeBus(AgentEventBus):
    """Bus de test : hérite du contrat, surcharge ``publish_nowait``.

    On n'appelle **pas** ``super().__init__()`` : pas de threads, pas
    de queue. Seuls ``publish_nowait`` et les accesseurs de test sont
    utilisés.
    """

    def __init__(self) -> None:
        self.published: list[AgentEvent] = []

    def publish_nowait(self, event: AgentEvent) -> None:  # noqa: D401
        self.published.append(event)

    def kinds(self) -> list[str]:
        return [e.kind.value for e in self.published]

    def payloads(self) -> list[dict]:
        return [e.data for e in self.published]


def _make_edit_tool(tmp_path) -> EditFileTool:
    """Construit un ``EditFileTool`` attaché à une sandbox tmp_path."""
    return EditFileTool(
        context=_FakeToolContext(
            sandbox=_FakeSandbox(tmp_path),
            workspace_root=tmp_path,
        )
    )


def _make_write_tool(tmp_path) -> WriteFileTool:
    """Construit un ``WriteFileTool`` attaché à une sandbox tmp_path."""
    return WriteFileTool(
        context=_FakeToolContext(
            sandbox=_FakeSandbox(tmp_path),
            workspace_root=tmp_path,
        )
    )


# ============================================================================
# A. EditFileTool — search/replace ancré
# ============================================================================


@pytest.mark.asyncio
async def test_edit_file_basic_replacement(tmp_path):
    """Remplacement unique : le contenu après = contenu fusionné."""
    target = tmp_path / "app.py"
    target.write_text("def a():\n    return 1\n", encoding="utf-8")

    tool = _make_edit_tool(tmp_path)
    result = await tool.run(
        path="app.py",
        old_string="return 1",
        new_string="return 42",
    )

    assert result.success is True
    assert result.metadata["replaced"] == 1
    assert "return 42" in target.read_text(encoding="utf-8")
    assert "return 1" not in target.read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_edit_file_old_string_missing_fails(tmp_path):
    """Ancre absente → success=False, fichier inchangé."""
    target = tmp_path / "app.py"
    original = "def a():\n    return 1\n"
    target.write_text(original, encoding="utf-8")

    tool = _make_edit_tool(tmp_path)
    result = await tool.run(
        path="app.py",
        old_string="return 999",
        new_string="return 42",
    )

    assert result.success is False
    assert result.metadata["occurrences"] == 0
    assert target.read_text(encoding="utf-8") == original


@pytest.mark.asyncio
async def test_edit_file_multiple_occurrences_without_replace_all_fails(
    tmp_path,
):
    """Ancre ambiguë sans replace_all → success=False, fichier inchangé."""
    target = tmp_path / "app.py"
    original = "x = 1\nx = 1\n"
    target.write_text(original, encoding="utf-8")

    tool = _make_edit_tool(tmp_path)
    result = await tool.run(
        path="app.py",
        old_string="x = 1",
        new_string="x = 2",
    )

    assert result.success is False
    assert result.metadata["occurrences"] == 2
    assert target.read_text(encoding="utf-8") == original


@pytest.mark.asyncio
async def test_edit_file_replace_all(tmp_path):
    """replace_all=True remplace toutes les occurrences."""
    target = tmp_path / "app.py"
    target.write_text("x = 1\nx = 1\nx = 1\n", encoding="utf-8")

    tool = _make_edit_tool(tmp_path)
    result = await tool.run(
        path="app.py",
        old_string="x = 1",
        new_string="x = 2",
        replace_all=True,
    )

    assert result.success is True
    assert result.metadata["replaced"] == 3
    assert target.read_text(encoding="utf-8") == "x = 2\nx = 2\nx = 2\n"


@pytest.mark.asyncio
async def test_edit_file_identical_old_new_rejected(tmp_path):
    """old_string == new_string → ValidationError pydantic → success=False."""
    target = tmp_path / "app.py"
    original = "abc"
    target.write_text(original, encoding="utf-8")

    tool = _make_edit_tool(tmp_path)
    result = await tool.run(
        path="app.py",
        old_string="abc",
        new_string="abc",
    )

    assert result.success is False
    assert target.read_text(encoding="utf-8") == original


@pytest.mark.asyncio
async def test_edit_file_missing_file_fails(tmp_path):
    """Fichier inexistant → success=False, pas de création."""
    tool = _make_edit_tool(tmp_path)
    result = await tool.run(
        path="nope.py",
        old_string="x",
        new_string="y",
    )

    assert result.success is False
    assert not (tmp_path / "nope.py").exists()


# ============================================================================
# A'. EditFileHandler — mapping step → args
# ============================================================================


def test_edit_file_handler_validate_missing_old_string():
    """Handler : old_string manquant → ValidationError."""
    handler = EditFileHandler()
    err = handler.validate({"path": "app.py"})
    assert isinstance(err, ValidationError)
    assert "old_string" in err.message


def test_edit_file_handler_get_tool_args():
    """Handler : mapping step → args complet."""
    handler = EditFileHandler()
    args = handler.get_tool_args({
        "path": "app.py",
        "old_string": "x",
        "new_string": "y",
        "replace_all": True,
    })
    assert args == {
        "path": "app.py",
        "old_string": "x",
        "new_string": "y",
        "replace_all": True,
    }


# ============================================================================
# B. BaseEditTool — cycle de vie last_read_content
# ============================================================================


class _FakeEditTool(BaseEditTool):
    """Handler de test : nom paramétrable, args identité."""

    def __init__(self, tool_name: str):
        self._tool_name = tool_name

    @property
    def tool_name(self) -> str:
        return self._tool_name

    def validate(self, step):
        return None

    def get_tool_args(self, step):
        return {}

    def get_timeline_message(self, step):
        return f"[{self.tool_name}] step"


@pytest.mark.asyncio
async def test_base_edit_tool_edit_without_prior_read_is_rejected():
    """edit_file sans read_file préalable → success=False, missing_prior_read."""
    tool = MagicMock()
    tool.run = AsyncMock(
        return_value=ToolResult(success=True, output="ok", error=None)
    )
    handler = _FakeEditTool("edit_file")
    orch = MagicMock()
    orch.tools = _FakeToolRegistry({"edit_file": tool})

    meta: dict = {}
    payload = json.loads(
        await handler.run(orch, {"path": "app.py"}, meta)
    )

    assert payload["success"] is False
    assert payload["error_type"] == "missing_prior_read"
    tool.run.assert_not_awaited()


@pytest.mark.asyncio
async def test_base_edit_tool_edit_with_prior_read_passes():
    """edit_file avec read_file préalable → exécution + purge."""
    tool = MagicMock()
    tool.run = AsyncMock(
        return_value=ToolResult(success=True, output="edited", error=None)
    )
    handler = _FakeEditTool("edit_file")
    orch = MagicMock()
    orch.tools = _FakeToolRegistry({"edit_file": tool})

    meta: dict = {META_LAST_READ_CONTENT: {"app.py": "old content"}}
    payload = json.loads(
        await handler.run(orch, {"path": "app.py"}, meta)
    )

    assert payload["success"] is True
    tool.run.assert_awaited_once()
    assert "app.py" not in meta[META_LAST_READ_CONTENT]


@pytest.mark.asyncio
async def test_base_edit_tool_write_file_purges_last_read():
    """write_file réussi purge l'entrée last_read_content du path."""
    tool = MagicMock()
    tool.run = AsyncMock(
        return_value=ToolResult(success=True, output="written", error=None)
    )
    handler = _FakeEditTool("write_file")
    orch = MagicMock()
    orch.tools = _FakeToolRegistry({"write_file": tool})

    meta: dict = {META_LAST_READ_CONTENT: {"app.py": "old content"}}
    await handler.run(orch, {"path": "app.py"}, meta)

    assert "app.py" not in meta[META_LAST_READ_CONTENT]


@pytest.mark.asyncio
async def test_base_edit_tool_failed_edit_does_not_purge():
    """edit_file échoué ne purge PAS last_read_content (retry possible)."""
    tool = MagicMock()
    tool.run = AsyncMock(
        return_value=ToolResult(
            success=False, output=None, error="anchor mismatch"
        )
    )
    handler = _FakeEditTool("edit_file")
    orch = MagicMock()
    orch.tools = _FakeToolRegistry({"edit_file": tool})

    meta: dict = {META_LAST_READ_CONTENT: {"app.py": "old content"}}
    await handler.run(orch, {"path": "app.py"}, meta)

    assert meta[META_LAST_READ_CONTENT]["app.py"] == "old content"


# ============================================================================
# C. WriteFileTool — overwrite guard
# ============================================================================


@pytest.mark.asyncio
async def test_write_file_refuses_existing_without_force(tmp_path):
    """Écrasement sans force_overwrite → refusé, fichier inchangé."""
    target = tmp_path / "app.py"
    # Fichier moyen (50 lignes) pour tester le chemin destructif
    original = "\n".join(f"line_{i}" for i in range(50))
    target.write_text(original, encoding="utf-8")

    tool = _make_write_tool(tmp_path)
    result = await tool.run(path="app.py", content="new")

    assert result.success is False
    assert result.metadata["blocked"] == "destructive_overwrite"
    assert target.read_text(encoding="utf-8") == original

@pytest.mark.asyncio
async def test_write_file_accepts_safe_append(tmp_path):
    """Append sûr (new_content commence par current) → accepté."""
    target = tmp_path / "app.py"
    original = "def foo():\n    return 1\n"
    target.write_text(original, encoding="utf-8")

    tool = _make_write_tool(tmp_path)
    result = await tool.run(
        path="app.py",
        content=original + "\ndef bar():\n    return 2\n",
    )

    assert result.success is True
    assert result.metadata["existed_before"] is True
    assert "def foo()" in target.read_text(encoding="utf-8")
    assert "def bar()" in target.read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_write_file_accepts_safe_insert(tmp_path):
    """Insert sûr (current est un substring de new_content) → accepté."""
    target = tmp_path / "app.py"
    original = "def foo():\n    return 1\n"
    target.write_text(original, encoding="utf-8")

    tool = _make_write_tool(tmp_path)
    # Insertion au début : current est un substring de content
    result = await tool.run(
        path="app.py",
        content="# header\n" + original,
    )

    assert result.success is True
    assert result.metadata["existed_before"] is True
    final = target.read_text(encoding="utf-8")
    assert "# header" in final
    assert "def foo()" in final

@pytest.mark.asyncio
async def test_write_file_refuses_destructive_with_content_in_error(tmp_path):
    """Écrasement destructif → refusé, contenu actuel dans l'erreur."""
    target = tmp_path / "app.py"
    # Contenu actuel : 200 lignes
    original = "\n".join(
        f"def func_{i}():\n    return {i}\n" for i in range(100)
    )
    target.write_text(original, encoding="utf-8")

    tool = _make_write_tool(tmp_path)
    # Contenu nouveau : 200 lignes complètement différentes
    new_content = "\n".join(
        f"class Class_{i}:\n    pass\n" for i in range(100)
    )
    result = await tool.run(path="app.py", content=new_content)

    assert result.success is False
    assert result.metadata["blocked"] == "destructive_overwrite"
    assert result.metadata["diff_size"] > 30
    assert result.error is not None
    assert "func_0" in result.error
    assert "---BEGIN CURRENT app.py---" in result.error

@pytest.mark.asyncio
async def test_write_file_allows_with_force(tmp_path):
    """force_overwrite=True → écriture autorisée."""
    target = tmp_path / "app.py"
    target.write_text("old", encoding="utf-8")

    tool = _make_write_tool(tmp_path)
    result = await tool.run(
        path="app.py",
        content="new",
        force_overwrite=True,
    )

    assert result.success is True
    assert target.read_text(encoding="utf-8") == "new"


@pytest.mark.asyncio
async def test_write_file_new_file_succeeds(tmp_path):
    """Nouveau fichier → pas de guard, écriture OK."""
    tool = _make_write_tool(tmp_path)
    result = await tool.run(path="fresh.py", content="hello")

    assert result.success is True
    assert (tmp_path / "fresh.py").read_text(encoding="utf-8") == "hello"


# ============================================================================
# D. plan_completed — déduplication (Bug 2)
# ============================================================================


def test_plan_completed_published_once():
    """log_finish puis log_complete → un seul plan_completed (reason=finish)."""
    bus = _FakeBus()
    meta: dict = {}

    log_finish(bus=bus, meta=meta)
    log_complete(result={}, meta=meta, bus=bus)

    assert bus.kinds().count("plan_completed") == 1
    payload = next(
        e.data for e in bus.published
        if e.kind is EventKind.PLAN_COMPLETED
    )
    assert payload["reason"] == "finish"


def test_plan_completed_no_warning_when_bus_none(caplog):
    """bus=None → pas d'event, pas de warning (log debug uniquement)."""
    meta: dict = {}

    with caplog.at_level(logging.WARNING):
        log_finish(bus=None, meta=meta)

    warnings = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert warnings == []
    # Le flag DOIT être posé même avec bus=None : c'est ce qui garantit
    # qu'un log_complete ultérieur ne publiera pas un event orphelin.
    assert meta[META_PLAN_COMPLETED_PUBLISHED] is True


# ============================================================================
# E. e2e — scénario du bug rejoué (msg 2 → msg 5)
# ============================================================================


@pytest.mark.asyncio
async def test_accumulation_e2e_regression(tmp_path):
    """Rejoue le bug : msg 2/3 ajoutent / et /signup, msg 5 ajoute /register.

    Avant fix : msg 5 écrasait tout (write_file avec new_content partiel).
    Après fix : msg 5 utilise edit_file ancré → les trois routes coexistent.
    """
    app = tmp_path / "app.py"
    initial = (
        "from flask import Flask\n"
        "app = Flask(__name__)\n"
        "\n"
        "@app.route('/')\n"
        "def index():\n"
        "    return 'Hello'\n"
        "\n"
        "@app.route('/signup')\n"
        "def signup():\n"
        "    return 'Signup'\n"
    )
    app.write_text(initial, encoding="utf-8")

    edit_tool = _make_edit_tool(tmp_path)

    anchor = (
        "@app.route('/signup')\n"
        "def signup():\n"
        "    return 'Signup'\n"
    )
    replacement = (
        anchor
        + "\n"
        + "@app.route('/register')\n"
        + "def register():\n"
        + "    return 'Register'\n"
    )

    result = await edit_tool.run(
        path="app.py",
        old_string=anchor,
        new_string=replacement,
    )

    assert result.success is True
    final = app.read_text(encoding="utf-8")

    assert "@app.route('/')" in final
    assert "@app.route('/signup')" in final
    assert "@app.route('/register')" in final
    assert "def index():" in final
    assert "def signup():" in final
    assert "def register():" in final
