# scripts/e2e/reporter.py

"""Report generation and display for E2E tests."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List

from e2e.catalog import CATEGORIES
from e2e.config import HELLO_FIXTURE, REPORT_FILE, WORKSPACE
from e2e.runner import TestResult


def build_report(results: List[TestResult]) -> Dict[str, Any]:
    """Build the report dict from a list of results."""
    total = len(results)
    passed = sum(r.success for r in results)
    failed = total - passed
    success_rate = (passed / total * 100) if total else 0

    return {
        "timestamp": datetime.now().isoformat(),
        "total_tests": total,
        "passed": passed,
        "failed": failed,
        "success_rate": success_rate,
        "workspace": str(WORKSPACE),
        "fixture": str(HELLO_FIXTURE),
        "categories": list(CATEGORIES),
        "results": [
            {
                "name": r.name,
                "command": r.command,
                "success": r.success,
                "duration": r.duration,
                "output": r.output,
                "error": r.error,
                "metadata": r.metadata,
            }
            for r in results
        ],
        "failed_tests": [
            {
                "name": r.name,
                "command": r.command,
                "error": r.error,
                "output": r.output,
            }
            for r in results
            if not r.success
        ],
    }


def print_summary(report: Dict[str, Any]) -> None:
    """Print the test summary to stdout."""
    print()
    print("=" * 60)
    print("📊 Test Summary")
    print("=" * 60)
    print(f"Total: {report['total_tests']}")
    print(f"✅ Passed: {report['passed']}")
    print(f"❌ Failed: {report['failed']}")
    print(f"📈 Success Rate: {report['success_rate']:.1f}%")

    if report["failed"] > 0:
        print()
        print("❌ Failed Tests:")
        for test in report["failed_tests"]:
            print(f"  - {test['name']}: {test['error']}")


def save_report(report: Dict[str, Any]) -> None:
    """Write the report JSON to disk."""
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def generate_report(results: List[TestResult]) -> Dict[str, Any]:
    """Build, print, and save the report. Returns the report dict."""
    report = build_report(results)
    print_summary(report)
    save_report(report)
    print()
    print(f"📄 Report saved to: {REPORT_FILE}")
    return report
