# tests/commands/test_context.py

"""Tests du Protocol ``CommandContext`` (compabilité structurelle)."""

from __future__ import annotations

from forgecode.commands import CommandContext
from tests.commands.conftest import FakeContext


def test_fake_context_satisfies_protocol() -> None:
    """``FakeContext`` est structurellement conforme au Protocol."""
    ctx: CommandContext = FakeContext()
    assert hasattr(ctx, "render")
    assert hasattr(ctx, "confirm")
    assert hasattr(ctx, "is_interactive")


def test_fake_context_render_captures() -> None:
    ctx = FakeContext()
    ctx.render("hello")
    assert ctx.rendered == ["hello"]


async def test_fake_context_confirm_default_true() -> None:
    ctx = FakeContext()
    assert await ctx.confirm("ok ?") is True


def test_fake_context_interactive_flag() -> None:
    assert FakeContext(interactive=False).is_interactive() is False
    assert FakeContext(interactive=True).is_interactive() is True
