# tests/commands/handlers/test_sandbox.py

"""Tests du handler ``sandbox``."""

from __future__ import annotations

from forgecode.commands.handlers.sandbox import sandbox_handler
from tests.commands.conftest import FakeContext


def test_sandbox_renders_permissions() -> None:
    ctx = FakeContext()
    sandbox_handler(ctx, "")
    assert "Permissions sandbox :" in ctx.rendered
    assert any("=" in line for line in ctx.rendered)
    assert any("modifier dans" in line for line in ctx.rendered)


def test_sandbox_ignores_args() -> None:
    ctx = FakeContext()
    sandbox_handler(ctx, "garbage --flag")
    assert "Permissions sandbox :" in ctx.rendered
