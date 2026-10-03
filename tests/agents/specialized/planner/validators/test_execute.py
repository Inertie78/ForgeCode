# tests/agents/specialized/planner/validators/test_execute.py

"""
Tests pour validate_execute.

Vérifie que :
    - run_tests est conservé tel quel
    - run_command pytest tests/ est converti en run_tests avec path
    - run_command pytest --version reste run_command
    - run_command vide retourne un step d'erreur explicite
    - run_command normale est conservée
"""

from __future__ import annotations

from forgecode.agents.specialized.planner.validators.execute import validate_execute


class TestRunTestsPreserved:
    """run_tests doit être conservé tel quel."""

    def test_keeps_tool_run_tests(self):
        step = {
            "type": "execute",
            "tool": "run_tests",
            "path": ".",
            "timeout": 60,
            "max_output": 1024,
        }
        result = validate_execute(step)
        assert result["tool"] == "run_tests"
        assert result["path"] == "."
        assert result["timeout"] == 60
        assert result["max_output"] == 1024

    def test_defaults_when_missing(self):
        step = {"type": "execute", "tool": "run_tests"}
        result = validate_execute(step)
        assert result["tool"] == "run_tests"
        assert result["path"] == "."
        assert result["timeout"] == 60
        assert result["max_output"] == 8000


class TestRunCommandPytestConversion:
    """run_command pytest ... doit être converti en run_tests."""

    def test_pytest_bare_converts_to_run_tests(self):
        step = {"type": "execute", "tool": "run_command", "command": "pytest"}
        result = validate_execute(step)
        assert result["tool"] == "run_tests"
        assert result["path"] == "."

    def test_pytest_with_path_extracts_path(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "pytest tests/unit/",
        }
        result = validate_execute(step)
        assert result["tool"] == "run_tests"
        assert result["path"] == "tests/unit/"

    def test_python_m_pytest_converts(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "python -m pytest tests/",
        }
        result = validate_execute(step)
        assert result["tool"] == "run_tests"
        assert result["path"] == "tests/"

    def test_pytest_with_flags_and_path(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "pytest -v tests/unit/",
        }
        result = validate_execute(step)
        assert result["tool"] == "run_tests"
        assert result["path"] == "tests/unit/"


class TestRunCommandPytestVersionNotConverted:
    """pytest --version reste run_command."""

    def test_pytest_version_stays_run_command(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "pytest --version",
        }
        result = validate_execute(step)
        assert result["tool"] == "run_command"
        assert result["command"] == "pytest --version"

    def test_pytest_help_stays_run_command(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "pytest --help",
        }
        result = validate_execute(step)
        assert result["tool"] == "run_command"
        assert result["command"] == "pytest --help"


class TestRunCommandNormal:
    """run_command normale est conservée."""

    def test_ls_command_kept(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "ls -la",
        }
        result = validate_execute(step)
        assert result["tool"] == "run_command"
        assert result["command"] == "ls -la"

    def test_command_from_content_field(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "content": "echo hello",
        }
        result = validate_execute(step)
        assert result["tool"] == "run_command"
        assert result["command"] == "echo hello"


class TestRunCommandMissing:
    """run_command vide retourne un step d'erreur explicite."""

    def test_no_command_returns_error_step(self):
        step = {"type": "execute", "tool": "run_command"}
        result = validate_execute(step)
        assert result["tool"] == "run_command"
        assert result.get("_validation_error")
        assert result["command"] == "false"  # échec explicite

    def test_empty_command_returns_error_step(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "",
        }
        result = validate_execute(step)
        assert result.get("_validation_error")

    def test_whitespace_command_returns_error_step(self):
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "   ",
        }
        result = validate_execute(step)
        assert result.get("_validation_error")


class TestUnknownTool:
    """Tool inconnu → traité comme run_command."""

    def test_unknown_tool_treated_as_run_command(self):
        step = {
            "type": "execute",
            "tool": "unknown_tool",
            "command": "echo test",
        }
        result = validate_execute(step)
        assert result["tool"] == "run_command"
        assert result["command"] == "echo test"

    def test_missing_tool_defaults_to_run_command(self):
        step = {"type": "execute", "command": "echo test"}
        result = validate_execute(step)
        assert result["tool"] == "run_command"
        assert result["command"] == "echo test"
