# tests/tools/system/test_run_tests_result.py

"""Tests unitaires du pipeline de résultat de RunTestsTool."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.tools.system.run_tests.report import (
    parse_raw_output,
    read_report,
)
from forgecode.tools.system.run_tests.result import build_result


# ============================================================================
# parse_raw_output
# ============================================================================

class TestParseRawOutput:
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


# ============================================================================
# read_report — les deux formats XML
# ============================================================================

class TestReadReportModernFormat:
    """Le format produit par pytest 9.x : <testsuites><testsuite/></testsuites>."""

    def test_parses_modern_format(self, tmp_path: Path):
        report = tmp_path / "report.xml"
        report.write_text(
            '<?xml version="1.0" encoding="utf-8"?>'
            '<testsuites name="pytest tests">'
            '<testsuite name="pytest" errors="0" failures="0" skipped="0" '
            'tests="3" time="0.007">'
            '<testcase classname="t" name="a" time="0.0"/>'
            '<testcase classname="t" name="b" time="0.0"/>'
            '<testcase classname="t" name="c" time="0.0"/>'
            "</testsuite></testsuites>",
            encoding="utf-8",
        )
        summary = read_report(report)
        assert summary["tests"] == 3
        assert summary["passed"] == 3
        assert summary["failed"] == 0
        assert summary["errors"] == 0

    def test_parses_legacy_format(self, tmp_path: Path):
        report = tmp_path / "report.xml"
        report.write_text(
            '<?xml version="1.0"?>'
            '<testsuite name="pytest" tests="2" failures="1" errors="0" '
            'skipped="0" time="0.5"/>',
            encoding="utf-8",
        )
        summary = read_report(report)
        assert summary["tests"] == 2
        assert summary["passed"] == 1
        assert summary["failed"] == 1


class TestReadReportErrors:
    def test_missing_file(self, tmp_path: Path):
        summary = read_report(tmp_path / "nope.xml")
        assert summary == {}

    def test_invalid_xml(self, tmp_path: Path):
        report = tmp_path / "bad.xml"
        report.write_text("<not xml", encoding="utf-8")
        summary = read_report(report)
        assert "error" in summary


# ============================================================================
# build_result — scénarios bout-en-bout
# ============================================================================

class TestBuildResultScenarios:
    CWD = Path("/tmp/ws")
    REPORT = Path("/tmp/ws/.pytest-report.xml")

    def _build(self, returncode, raw_output, summary):
        return build_result(
            returncode=returncode,
            raw_output=raw_output,
            summary=summary,
            truncated=False,
            timeout=60,
            cwd=self.CWD,
            report_path=self.REPORT,
        )

    def test_three_passed_modern_xml(self):
        result = self._build(
            returncode=0,
            raw_output="3 passed in 0.05s",
            summary={"tests": 3, "passed": 3, "failed": 0, "errors": 0,
                     "skipped": 0, "duration": 0.05},
        )
        assert result.success is True
        assert result.metadata["status"] == "PASSED"
        assert result.output["summary"]["tests"] == 3

    def test_fallback_when_xml_empty_but_raw_has_passed(self):
        """Cœur du bug : XML vide mais raw_output dit '3 passed'."""
        result = self._build(
            returncode=0,
            raw_output="3 passed in 0.05s",
            summary={"tests": 0, "passed": 0, "failed": 0, "errors": 0,
                     "skipped": 0, "duration": 0.0},
        )
        assert result.success is True
        assert result.metadata["status"] == "PASSED"
        assert result.output["summary"]["tests"] == 3
        assert result.output["summary"]["source"] == "raw_output_fallback"

    def test_collection_error(self):
        """ModuleNotFoundError → returncode 2 → ERRORS, success=False."""
        result = self._build(
            returncode=2,
            raw_output="1 error in 0.10s",
            summary={"tests": 0, "passed": 0, "failed": 0, "errors": 1,
                     "skipped": 0, "duration": 0.0},
        )
        assert result.success is False
        assert result.metadata["status"] == "ERRORS"
        assert result.error is not None
        assert "collection" in result.error.lower()

    def test_no_tests_collected(self):
        """returncode 5 → NO_TESTS, success=False."""
        result = self._build(
            returncode=5,
            raw_output="no tests ran in 0.01s",
            summary={},
        )
        assert result.success is False
        assert result.metadata["status"] == "NO_TESTS"

    def test_failed_tests(self):
        """returncode 1 → FAILED, success=False."""
        result = self._build(
            returncode=1,
            raw_output="1 failed, 2 passed in 0.5s",
            summary={"tests": 3, "passed": 2, "failed": 1, "errors": 0,
                     "skipped": 0, "duration": 0.5},
        )
        assert result.success is False
        assert result.metadata["status"] == "FAILED"
        assert result.error is not None
        assert "1" in result.error

    def test_timeout_or_interrupted(self):
        """returncode 2 sans erreur → INTERRUPTED."""
        result = self._build(
            returncode=2,
            raw_output="",
            summary={},
        )
        assert result.success is False
        assert result.metadata["status"] == "INTERRUPTED"

    def test_returncode_none(self):
        result = self._build(
            returncode=None,
            raw_output="",
            summary={},
        )
        assert result.success is False
        assert result.metadata["status"] == "INTERNAL_ERROR"
