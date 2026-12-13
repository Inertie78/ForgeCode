# tests/commands/adapters/test_cli.py

"""Tests de ``CliContext``."""

from __future__ import annotations

from forgecode.commands import CommandContext
from forgecode.commands.adapters import CliContext


def test_cli_context_render_uses_print_by_default(capsys) -> None:
    ctx = CliContext()
    ctx.render("hello")
    captured = capsys.readouterr()
    assert captured.out == "hello\n"


def test_cli_context_render_uses_injected_echo() -> None:
    captured: list[str] = []
    ctx = CliContext(echo=captured.append)
    ctx.render("hello")
    assert captured == ["hello"]


async def test_cli_context_confirm_always_true() -> None:
    ctx = CliContext(echo=lambda _: None)
    assert await ctx.confirm("ok ?") is True
    assert await ctx.confirm("vraiment ?") is True


def test_cli_context_not_interactive() -> None:
    ctx = CliContext(echo=lambda _: None)
    assert ctx.is_interactive() is False


def test_cli_context_satisfies_protocol() -> None:
    """Vérifie structurellement la conformité au Protocol CommandContext."""
    ctx: CommandContext = CliContext(echo=lambda _: None)
    assert hasattr(ctx, "render")
    assert hasattr(ctx, "confirm")
    assert hasattr(ctx, "is_interactive")
