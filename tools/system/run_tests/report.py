# tools/system/run_tests/report.py

"""Lecture et parsing du rapport JUnit XML de pytest."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

# Regex de fallback sur la sortie texte pytest
_RE_PASSED = re.compile(r"(\d+)\s+passed")
_RE_FAILED = re.compile(r"(\d+)\s+failed")
_RE_ERRORS = re.compile(r"(\d+)\s+errors?")
_RE_SKIPPED = re.compile(r"(\d+)\s+skipped")


def read_report(report_path: Path) -> dict[str, object]:
    """
    Lit le rapport JUnit XML et retourne un dict de synthèse.

    Gère les deux formats pytest :
        - <testsuites><testsuite .../></testsuites>  (moderne)
        - <testsuite .../>                            (ancien)

    En cas d'erreur, retourne un dict contenant une clé "error".
    """
    if not report_path.exists():
        return {}

    try:
        root = ET.parse(report_path).getroot()
    except (OSError, ET.ParseError) as exc:
        return {
            "error": (
                "Unable to read pytest JUnit XML report: "
                f"{exc}"
            ),
        }

    # Normalisation : toujours travailler sur un <testsuite>
    if root.tag == "testsuites":
        # Compat retro : attributs directement sur <testsuites>
        # (non-standard mais toléré pour ne pas casser d'anciens rapports)
        if "tests" in root.attrib:
            return _parse_suite(root)

        # Cas standard pytest 9.x : agréger les enfants <testsuite>
        suites = root.findall("testsuite")
        if not suites:
            return {
                "error": "Empty <testsuites> node in JUnit XML report.",
            }
        return _aggregate_suites(suites)

    if root.tag == "testsuite":
        return _parse_suite(root)

    return {
        "error": f"Unexpected root tag in JUnit XML: <{root.tag}>",
    }


def _aggregate_suites(suites: list[ET.Element]) -> dict[str, object]:
    """Agrège plusieurs <testsuite> (rare, mais possible)."""
    totals = {"tests": 0, "failed": 0, "errors": 0, "skipped": 0, "duration": 0.0}

    for suite in suites:
        try:
            totals["tests"] += int(suite.attrib.get("tests", 0))
            totals["failed"] += int(suite.attrib.get("failures", 0))
            totals["errors"] += int(suite.attrib.get("errors", 0))
            totals["skipped"] += int(suite.attrib.get("skipped", 0))
            totals["duration"] += float(suite.attrib.get("time", 0.0))
        except (TypeError, ValueError) as exc:
            return {
                "error": (
                    "Invalid attribute in <testsuite>: "
                    f"{exc}"
                ),
            }

    totals["passed"] = max(
        totals["tests"] - totals["failed"] - totals["errors"] - totals["skipped"],
        0,
    )
    return totals


def _parse_suite(suite: ET.Element) -> dict[str, object]:
    """Parse un unique <testsuite>."""
    try:
        tests = int(suite.attrib.get("tests", 0))
        failures = int(suite.attrib.get("failures", 0))
        errors = int(suite.attrib.get("errors", 0))
        skipped = int(suite.attrib.get("skipped", 0))
        duration = float(suite.attrib.get("time", 0.0))
    except (TypeError, ValueError) as exc:
        return {
            "error": (
                "Invalid pytest JUnit XML report format: "
                f"{exc}"
            ),
        }

    passed = max(tests - failures - errors - skipped, 0)

    return {
        "tests": tests,
        "passed": passed,
        "failed": failures,
        "errors": errors,
        "skipped": skipped,
        "duration": duration,
    }


def parse_raw_output(raw_output: str) -> dict[str, int]:
    """
    Fallback : extrait les compteurs depuis la sortie texte pytest.

    Utilisé quand le rapport XML est absent ou illisible.
    Retourne un dict avec les clés trouvées (les autres valent 0).
    """
    return {
        "passed": _extract_int(_RE_PASSED, raw_output),
        "failed": _extract_int(_RE_FAILED, raw_output),
        "errors": _extract_int(_RE_ERRORS, raw_output),
        "skipped": _extract_int(_RE_SKIPPED, raw_output),
    }


def _extract_int(pattern: re.Pattern[str], text: str) -> int:
    match = pattern.search(text)
    return int(match.group(1)) if match else 0


def is_empty_report(
    tests: object,
    failures: object,
    errors: object,
) -> bool:
    """Détecte un rapport sans aucun test."""
    return (
        isinstance(tests, int)
        and tests == 0
        and isinstance(failures, int)
        and failures == 0
        and isinstance(errors, int)
        and errors == 0
    )


__all__ = [
    "read_report",
    "parse_raw_output",
    "is_empty_report",
]
