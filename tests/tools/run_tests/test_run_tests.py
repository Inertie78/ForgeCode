# tests/tools/system/run_tests/test_run_tests.py

"""Tests unitaires du tool RunTestsTool et de ses helpers."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tools.base_tool import ToolResult
from tools.system.run_tests.args import RunTestsArgs
from tools.system.run_tests.execution import build_command
from tools.system.run_tests.output import prepare_output
from tools.system.run_tests.report import is_empty_report, read_report
from tools.system.run_tests.result import build_result, error_result
from tools.system.run_tests.sandbox import resolve_test_directory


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
        raw, truncated = prepare_output(b"out", b"err", 100)
        assert "out" in raw
        assert "[stderr]" in raw
        assert "err" in raw

    def test_truncation(self):
        raw, truncated = prepare_output(b"x" * 200, b"", 100)
        assert truncated is True
        assert raw.endswith("...[truncated]...")
        assert len(raw) <= 100 + len("\n...[truncated]...")

    def test_no_truncation(self):
        raw, truncated = prepare_output(b"x" * 50, b"", 100)
        assert truncated is False

    def test_empty_inputs(self):
        raw, truncated = prepare_output(b"", b"", 100)
        assert raw == ""
        assert truncated is False


# ===========================================================================
# report.read_report / is_empty_report
# ===========================================================================

class TestReadReport:
    def test_missing_file(self, tmp_path):
        assert read_report(tmp_path / "nope.xml") == {}

    def test_valid_report(self, tmp_path):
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
        assert summary["passed"] == 4  # 10 - 2 - 1 - 3
        assert summary["duration"] == 1.5

    def test_invalid_xml(self, tmp_path):
        report = tmp_path / "report.xml"
        report.write_text("<not xml")

        summary = read_report(report)

        assert "error" in summary

    def test_invalid_attributes(self, tmp_path):
        xml = '<testsuites tests="abc"></testsuites>'
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)

        assert "error" in summary

    def test_passed_cannot_be_negative(self, tmp_path):
        xml = (
            '<testsuites tests="1" failures="5" errors="5" '
            'skipped="5" time="0.5"></testsuites>'
        )
        report = tmp_path / "report.xml"
        report.write_text(xml)

        summary = read_report(report)
        assert summary["passed"] == 0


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
    def _make(self, summary, returncode):
        return build_result(
            returncode=returncode,
            raw_output="out",
            summary=summary,
            truncated=False,
            timeout=120,
            cwd=Path("/tmp"),
            report_path=Path("/tmp/report.xml"),
        )

    def test_pass(self):
        r = self._make({"tests": 10, "failed": 0, "errors": 0, "passed": 10}, 0)
        assert r.success is True
        assert r.metadata["status"] == "PASS"

    def test_fail_with_failures(self):
        r = self._make({"tests": 10, "failed": 2, "errors": 0, "passed": 8}, 1)
        assert r.success is False
        assert r.metadata["status"] == "FAIL"
        assert r.error is not None
        assert "Tests failed" in r.error

    def test_fail_without_failures(self):
        r = self._make({"tests": 10, "failed": 0, "errors": 0, "passed": 10}, 1)
        assert r.success is False
        assert r.error is not None
        assert "Test execution failed" in r.error

    def test_report_error(self):
        r = self._make({"error": "XML invalid"}, 1)
        assert r.success is False
        assert r.metadata["status"] == "FAIL"
        assert r.error is not None
        assert "XML invalid" in r.error

    def test_returncode_none(self):
        r = self._make({"tests": 5, "failed": 0, "errors": 0, "passed": 5}, None)
        assert r.success is False
        assert r.error is not None
        assert "unexpectedly" in r.error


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

    def test_path_not_dir(self, tmp_path):
        f = tmp_path / "file.py"
        f.write_text("x")
        tool = MagicMock()
        sandbox = MagicMock()
        sandbox.resolve.return_value = f
        tool.get_sandbox.return_value = sandbox

        result = resolve_test_directory(tool, "file.py")
        assert isinstance(result, ToolResult)
        assert result.error is not None
        assert "not a directory" in result.error