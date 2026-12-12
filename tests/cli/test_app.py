# tests/cli/test_app.py

"""Tests du CLI unifié ``forge``."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

from typer.testing import CliRunner

from forgecode.cli.app import _root_callback, app


runner = CliRunner()


def test_root_callback_launches_tui_when_no_subcommand():
    """_root_callback lance la TUI si invoked_subcommand est None."""
    mock_ctx = MagicMock()
    mock_ctx.invoked_subcommand = None

    with patch("forgecode.cli.app._launch_tui") as mock_tui, \
         patch("sys.exit") as mock_exit:
        _root_callback(mock_ctx)
        mock_tui.assert_called_once()
        mock_exit.assert_called_once_with(0)


def test_root_callback_does_not_launch_tui_when_subcommand():
    """_root_callback ne lance PAS la TUI si invoked_subcommand est défini."""
    mock_ctx = MagicMock()
    mock_ctx.invoked_subcommand = "version"

    with patch("forgecode.cli.app._launch_tui") as mock_tui, \
         patch("sys.exit"):
        _root_callback(mock_ctx)
        mock_tui.assert_not_called()


def test_forge_help_lists_commands():
    """forge --help doit lister les sous-commandes."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "chat" in result.output
    assert "benchmark" in result.output
    assert "version" in result.output


def test_forge_version():
    """forge version doit afficher la version."""
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "ForgeCode" in result.output
