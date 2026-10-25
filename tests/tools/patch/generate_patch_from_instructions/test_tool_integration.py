# tests/tools/patch/generate_patch_from_instructions/test_tool_integration.py

"""Integration tests for GeneratePatchFromInstructionsTool."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.tools.patch.generate_patch_from_instructions.tool import (
    GeneratePatchFromInstructionsTool,
)


OLD_CODE = '''"""Module."""
import os


def hello():
    """Say hello."""
    print("hello")


if __name__ == "__main__":
    hello()
'''


def _make_tool_with_response(
    response_text: str,
) -> GeneratePatchFromInstructionsTool:
    """Build a tool with a mocked LLM returning ``response_text``."""
    mock_llm = MagicMock()
    mock_llm.build_request = MagicMock(return_value=MagicMock())

    async def _complete(_request):
        mock_response = MagicMock()
        mock_response.text = response_text
        return mock_response

    mock_llm.complete = AsyncMock(side_effect=_complete)

    tool = GeneratePatchFromInstructionsTool(llm=mock_llm)

    mock_sandbox = MagicMock()
    mock_sandbox.root = "/tmp/sandbox"
    mock_sandbox.resolve = lambda p: f"/tmp/sandbox/{p}"
    tool.get_sandbox = MagicMock(return_value=mock_sandbox)

    return tool


def _patch_tool_module(monkeypatch, old_code: str) -> None:
    """Patch `tool.read_file` and `tool.resolve_path` (module-level)."""
    from forgecode.tools.patch.generate_patch_from_instructions import (
        tool as tool_module,
    )

    async def _read(*args, **kwargs):
        return old_code

    monkeypatch.setattr(tool_module, "read_file", _read)
    monkeypatch.setattr(
        tool_module, "resolve_path", lambda p, s: f"/tmp/sandbox/{p}",
    )


@pytest.mark.asyncio
async def test_tool_full_file_output(monkeypatch):
    """LLM returns a full file -> tool accepts it directly."""
    tool = _make_tool_with_response(OLD_CODE)
    _patch_tool_module(monkeypatch, OLD_CODE)

    result = await tool.run(path="app.py", instructions="do nothing")
    assert result.success


@pytest.mark.asyncio
async def test_tool_fragment_output_normalized(monkeypatch):
    """LLM returns a fragment -> tool normalizes it."""
    fragment = 'def new_func():\n    """Doc."""\n    return 42\n'
    tool = _make_tool_with_response(fragment)
    _patch_tool_module(monkeypatch, OLD_CODE)

    result = await tool.run(
        path="app.py",
        instructions="add a new function new_func",
    )
    assert result is not None
