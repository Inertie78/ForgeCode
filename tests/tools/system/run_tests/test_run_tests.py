# tests/tools/system/run_tests/test_run_tests.py

"""Tests unitaires du tool RunTestsTool et de ses helpers."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from forgecode.tools.base_tool import ToolResult
from forgecode.tools.system.run_tests.args import RunTestsArgs
from forgecode.tools.system.run_tests.execution import build_command
from forgecode.tools.system.run_tests.output import prepare_output
from forgecode.tools.system.run_tests.report import (
    is_empty_report,
    parse_raw_output,
    read_report,
)
from forgecode.tools.system.run_tests.result import build_result, error_result
from forgecode.tools.system.run_tests.sandbox import resolve_test_directory


# ===========================================================================
# args
# ===========================================================================

class TestRunTestsArgs:
    def test_defaults(self):
        args = RunTestsArgs()
        assert args.path == "."
        assert args.timeout == 120
        assert args.max_output == 8000

    def test_custom(self):
        args = RunTestsArgs(path="tests", timeout=60, max_output=4000)
        assert args.path == "tests"
        assert args.timeout == 60

    def test_timeout_must_be_positive(self):
        with pytest.raises(Exception):
            RunTestsArgs(timeout=0)

    def test_max_output_minimum(self):
        with pytest.raises(Exception):
            RunTestsArgs(max_output=50)


# ===========================================================================
# execution.build_command
# ===========================================================================

class TestBuildCommand:
    def test_basic(self, tmp_path):
        report = tmp_path / ".pytest-report.xml"
        cmd = build_command(report)
        assert cmd[0] == "pytest"
        assert "-q" in cmd
        assert f"--junitxml={report}" in cmd


# ===========================================================================
# output.prepare_output
# ===========================================================================

class TestPrepareOutput:
    def test_stdout_only(self):
        raw, truncated = prepare_output(b"hello", b"", 100)
        assert raw == "hello"
        assert truncated is False

    def test_stdout_and_stderr(self):
        raw, _ = prepare_output(b"out", b"err", 100)
        assert "out" in raw
        assert "[stderr]" in raw
        assert "err" in raw

    def test_truncation(self):
        raw, truncated = prepare_output(b"x" * 200, b"", 100)
        assert truncated is True
        assert raw.endswith("...[truncated]...")
        assert len(raw) <= 100 + len("\n...[truncated]...")

    def test_no_truncation(self):
        _, truncated = prepare_output(b"x" * 50, b"", 100)
        assert truncated is False

    def test_empty_inputs(self):
        raw, truncated = prepare_output(b"", b"", 100)
        assert raw == ""
        assert truncated is False


# ===========================================================================
# report.read_report / is_empty_report / parse_raw_output
# ===========================================================================

class TestReadReport:
    # ------------------------------------------------------------------
    # Cas de base
    # ------------------------------------------------------------------

    def test_missing_file(self, tmp_path):
        assert read_report(tmp_path / "nope.xml") == {}

    def test_invalid_xml(self, tmp_path):
        report = tmp_path / "report.xml"
        report.write_text("<not xml")
        summary = read_report(report)
        assert "error" in summary

    # ------------------------------------------------------------------
    # Format moderne pytest : <testsuites><testsuite tests="N"/></testsuites>
    # ------------------------------------------------------------------

    def test_modern_pytest_format(self, tmp_path):
        """Format réel produit par pytest 9.x."""
        xml = (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<testsuites name="pytest tests">'
            '<testsuite name="pytest" errors="0" failures="0" skipped="0" '
            'tests="3" time="0.007">'
            '<testcase classname="t" name="a" time="0.0"/>'
            '<testcase classname="t" name="b" time="0.0"/>'
            '<testcase classname="t" name="c" time="0.0"/>'
            '</testsuite></testsuites>'
        )
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        assert summary["tests"] == 3
        assert summary["passed"] == 3
        assert summary["failed"] == 0
        assert summary["errors"] == 0

    def test_modern_format_with_failures(self, tmp_path):
        xml = (
            '<testsuites name="pytest tests">'
            '<testsuite name="pytest" errors="1" failures="2" skipped="3" '
            'tests="10" time="1.5"/>'
            '</testsuites>'
        )
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        assert summary["tests"] == 10
        assert summary["failed"] == 2
        assert summary["errors"] == 1
        assert summary["skipped"] == 3
        assert summary["passed"] == 4  # 10 - 2 - 1 - 3
        assert summary["duration"] == 1.5

    # ------------------------------------------------------------------
    # Format legacy : <testsuites tests="N"/> avec attributs directs
    # (non-standard mais toléré pour compat)
    # ------------------------------------------------------------------

    def test_legacy_testsuites_with_attributes(self, tmp_path):
        """Compat retro : attributs directement sur <testsuites>."""
        xml = (
            '<testsuites tests="10" failures="2" errors="1" '
            'skipped="3" time="1.5"></testsuites>'
        )
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        assert summary["tests"] == 10
        assert summary["failed"] == 2
        assert summary["errors"] == 1
        assert summary["skipped"] == 3
        assert summary["passed"] == 4
        assert summary["duration"] == 1.5

    # ------------------------------------------------------------------
    # Format simple : <testsuite> racine
    # ------------------------------------------------------------------

    def test_legacy_testsuite_root(self, tmp_path):
        xml = (
            '<testsuite name="pytest" tests="5" failures="1" '
            'errors="0" skipped="0" time="0.3"/>'
        )
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        assert summary["tests"] == 5
        assert summary["failed"] == 1
        assert summary["passed"] == 4

    # ------------------------------------------------------------------
    # Cas d'erreur / robustesse
    # ------------------------------------------------------------------

    def test_invalid_attributes(self, tmp_path):
        xml = '<testsuite tests="abc"></testsuite>'
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        assert "error" in summary

    def test_passed_cannot_be_negative(self, tmp_path):
        """Cas pathologique : plus de failures que de tests."""
        xml = (
            '<testsuite tests="1" failures="5" errors="5" '
            'skipped="5" time="0.5"/>'
        )
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        # "passed" doit être clampé à 0
        assert "error" not in summary
        assert summary["passed"] == 0

    def test_empty_testsuites(self, tmp_path):
        xml = '<testsuites name="pytest"></testsuites>'
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        assert "error" in summary

    def test_unexpected_root_tag(self, tmp_path):
        xml = '<foobar tests="3"/>'
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        assert "error" in summary


class TestParseRawOutput:
    """Fallback : extraction des compteurs depuis la sortie texte pytest."""

    def test_three_passed(self):
        out = parse_raw_output("...\n3 passed in 0.05s\n")
        assert out["passed"] == 3
        assert out["failed"] == 0
        assert out["errors"] == 0

    def test_mixed(self):
        out = parse_raw_output("2 passed, 1 failed, 3 errors in 1.5s")
        assert out["passed"] == 2
        assert out["failed"] == 1
        assert out["errors"] == 3

    def test_collection_error(self):
        out = parse_raw_output("1 error in 0.10s")
        assert out["errors"] == 1
        assert out["passed"] == 0

    def test_no_match(self):
        out = parse_raw_output("garbage output")
        assert out == {"passed": 0, "failed": 0, "errors": 0, "skipped": 0}


class TestIsEmptyReport:
    def test_empty(self):
        assert is_empty_report(0, 0, 0) is True

    def test_not_empty(self):
        assert is_empty_report(1, 0, 0) is False

    def test_wrong_types(self):
        assert is_empty_report("0", 0, 0) is False


# ===========================================================================
# result.error_result / build_result
# ===========================================================================

class TestErrorResult:
    def test_basic(self):
        r = error_result("boom")
        assert r.success is False
        assert r.error == "boom"
        assert r.metadata == {}

    def test_with_metadata(self):
        r = error_result("boom", metadata={"k": "v"})
        assert r.metadata == {"k": "v"}


class TestBuildResult:
    """Tests du nouveau contrat de statut (post-fix RunTestsTool)."""

    def _make(self, summary, returncode, raw_output="out"):
        return build_result(
            returncode=returncode,
            raw_output=raw_output,
            summary=summary,
            truncated=False,
            timeout=120,
            cwd=Path("/tmp"),
            report_path=Path("/tmp/report.xml"),
        )

    # ------------------------------------------------------------------
    # Succès
    # ------------------------------------------------------------------

    def test_pass(self):
        r = self._make(
            {"tests": 10, "failed": 0, "errors": 0, "passed": 10},
            returncode=0,
        )
        assert r.success is True
        assert r.metadata["status"] == "PASSED"

    def test_pass_from_raw_fallback(self):
        """XML vide mais raw_output contient '3 passed' → fallback."""
        r = self._make(
            {"tests": 0, "failed": 0, "errors": 0, "passed": 0, "duration": 0.0},
            returncode=0,
            raw_output="3 passed in 0.05s",
        )
        assert r.success is True
        assert r.metadata["status"] == "PASSED"
        assert r.output["summary"]["tests"] == 3
        assert r.output["summary"]["source"] == "raw_output_fallback"

    # ------------------------------------------------------------------
    # Échecs de tests
    # ------------------------------------------------------------------

    def test_fail_with_failures(self):
        r = self._make(
            {"tests": 10, "failed": 2, "errors": 0, "passed": 8},
            returncode=1,
        )
        assert r.success is False
        assert r.metadata["status"] == "FAILED"
        assert r.error is not None
        # ✅ Le message contient "failed" (insensible à la casse)
        assert "failed" in r.error.lower()

    def test_fail_without_failures_but_returncode_1(self):
        """returncode 1 sans failed/errors : ambigu, doit être FAILED."""
        r = self._make(
            {"tests": 10, "failed": 0, "errors": 0, "passed": 10},
            returncode=1,
        )
        assert r.success is False
        assert r.metadata["status"] == "FAILED"
        assert r.error is not None
        assert "Tests failed" in r.error

    # ------------------------------------------------------------------
    # Erreurs de collection (returncode 2)
    # ------------------------------------------------------------------

    def test_collection_error(self):
        """ModuleNotFoundError → returncode 2 → ERRORS."""
        r = self._make(
            {"tests": 0, "failed": 0, "errors": 1, "passed": 0},
            returncode=2,
            raw_output="1 error in 0.10s",
        )
        assert r.success is False
        assert r.metadata["status"] == "ERRORS"
        assert r.error is not None
        assert "collection" in r.error.lower()

    def test_interrupted_without_errors(self):
        """returncode 2 sans erreur détectée → INTERRUPTED."""
        r = self._make({}, returncode=2)
        assert r.success is False
        assert r.metadata["status"] == "INTERRUPTED"

    # ------------------------------------------------------------------
    # Aucun test (returncode 5)
    # ------------------------------------------------------------------

    def test_no_tests_collected(self):
        r = self._make({}, returncode=5, raw_output="no tests ran in 0.01s")
        assert r.success is False
        assert r.metadata["status"] == "NO_TESTS"

    # ------------------------------------------------------------------
    # Erreur de rapport XML
    # ------------------------------------------------------------------

    def test_report_error(self):
        """XML illisible + returncode 1 → FAILED avec message d'erreur."""
        r = self._make({"error": "XML invalid"}, returncode=1)
        assert r.success is False
        assert r.metadata["status"] == "FAILED"
        # Le message doit mentionner l'erreur de rapport OU l'échec des tests
        assert r.error is not None

    # ------------------------------------------------------------------
    # Cas dégénérés
    # ------------------------------------------------------------------

    def test_returncode_none(self):
        r = self._make(
            {"tests": 5, "failed": 0, "errors": 0, "passed": 5},
            returncode=None,
        )
        assert r.success is False
        assert r.metadata["status"] == "INTERNAL_ERROR"
        assert r.error is not None
        assert "unexpectedly" in r.error.lower()

    def test_unexpected_returncode(self):
        """returncode 99 inattendu → FAILED."""
        r = self._make(
            {"tests": 5, "failed": 0, "errors": 0, "passed": 5},
            returncode=99,
        )
        assert r.success is False
        assert r.metadata["status"] == "FAILED"
        assert r.error is not None
        assert "99" in r.error


# ===========================================================================
# sandbox.resolve_test_directory
# ===========================================================================

class TestResolveTestDirectory:
    def test_no_sandbox(self):
        tool = MagicMock()
        tool.get_sandbox.return_value = None
        result = resolve_test_directory(tool, ".")
        assert isinstance(result, ToolResult)
        assert result.success is False

    def test_valid_dir(self, tmp_path):
        tool = MagicMock()
        sandbox = MagicMock()
        sandbox.resolve.return_value = tmp_path
        tool.get_sandbox.return_value = sandbox

        result = resolve_test_directory(tool, ".")
        assert result == tmp_path

    def test_path_not_exists(self, tmp_path):
        tool = MagicMock()
        sandbox = MagicMock()
        sandbox.resolve.return_value = tmp_path / "nope"
        tool.get_sandbox.return_value = sandbox

        result = resolve_test_directory(tool, "nope")
        assert isinstance(result, ToolResult)
        assert result.error is not None
        assert "not found" in result.error

    def test_path_is_file(self, tmp_path):
        """Un fichier est accepté (nouveau contrat : fichiers OU répertoires)."""
        f = tmp_path / "file.py"
        f.write_text("x")
        tool = MagicMock()
        sandbox = MagicMock()
        sandbox.resolve.return_value = f
        tool.get_sandbox.return_value = sandbox

        result = resolve_test_directory(tool, "file.py")
        assert isinstance(result, Path)
        assert result.name == "file.py"
        assert result.is_file()
