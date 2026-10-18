# tests/cli/test_input_utils.py

import pytest
from forgecode.chat.core.input_utils import smart_input


def _install_inputs(monkeypatch, inputs):
    """Remplace builtins.input par une séquence d'entrées fournies."""
    it = iter(inputs)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(it))
    return it


@pytest.mark.asyncio
async def test_smart_input_single_line(monkeypatch):
    _install_inputs(monkeypatch, ["hello"])
    assert await smart_input("> ") == "hello"


@pytest.mark.asyncio
async def test_smart_input_multiline(monkeypatch):
    # "first\\" -> continuation (le \ est retiré) puis "second" termine la saisie
    _install_inputs(monkeypatch, ["first\\", "second"])
    assert await smart_input("> ") == "first\nsecond"


@pytest.mark.asyncio
async def test_smart_input_command(monkeypatch):
    _install_inputs(monkeypatch, ["/quit"])
    assert await smart_input("> ") == "/quit"


@pytest.mark.asyncio
async def test_smart_input_command_strips_whitespace(monkeypatch):
    _install_inputs(monkeypatch, ["   /help   "])
    assert await smart_input("> ") == "/help"


@pytest.mark.asyncio
async def test_smart_input_propagates_eof(monkeypatch):
    def raise_eof(prompt=""):
        raise EOFError

    monkeypatch.setattr("builtins.input", raise_eof)

    with pytest.raises(EOFError):
        await smart_input("> ")
