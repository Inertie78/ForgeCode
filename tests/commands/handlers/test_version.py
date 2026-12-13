# tests/commands/handlers/test_version.py

"""Tests du handler ``version``."""

from __future__ import annotations

import sys

import forgecode
from forgecode.commands.handlers.version import version_handler
from tests.commands.conftest import FakeContext


def test_version_renders_forgecode_and_python() -> None:
    ctx = FakeContext()
    version_handler(ctx, "")
    assert f"ForgeCode {forgecode.__version__}" in ctx.rendered
    assert f"Python {sys.version.split()[0]}" in ctx.rendered
    assert len(ctx.rendered) == 2


def test_version_ignores_args() -> None:
    ctx = FakeContext()
    version_handler(ctx, "ignored --json")
    assert len(ctx.rendered) == 2
