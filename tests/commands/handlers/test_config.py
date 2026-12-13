# tests/commands/handlers/test_config.py

"""Tests du handler ``config``."""

from __future__ import annotations

import json

from forgecode.commands.handlers.config import config_handler
from tests.commands.conftest import FakeContext


def test_config_renders_header_and_settings() -> None:
    ctx = FakeContext()
    config_handler(ctx, "")
    assert "Configuration ForgeCode :" in ctx.rendered
    assert "=" * 40 in ctx.rendered
    # Au moins quelques clés de settings
    settings_lines = [line for line in ctx.rendered[2:] if line.startswith("  ")]
    assert len(settings_lines) > 0
    assert all(":" in line for line in settings_lines)


def test_config_json_output_parses() -> None:
    ctx = FakeContext()
    config_handler(ctx, "--json")
    assert len(ctx.rendered) == 1
    data = json.loads(ctx.rendered[0])
    assert isinstance(data, dict)
    assert len(data) > 0
