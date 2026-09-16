# tools/system/run_tests/report.py

"""Lecture et parsing du rapport JUnit XML de pytest."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path


def read_report(report_path: Path) -> dict[str, object]:
    """
    Lit le rapport JUnit XML et retourne un dict de synthèse.

    En cas d'erreur (fichier manquant, XML invalide, attributs invalides),
    retourne un dict contenant une clé "error".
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

    try:
        tests = int(root.attrib.get("tests", 0))
        failures = int(root.attrib.get("failures", 0))
        errors = int(root.attrib.get("errors", 0))
        skipped = int(root.attrib.get("skipped", 0))
        duration = float(root.attrib.get("time", 0.0))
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


__all__ = ["read_report", "is_empty_report"]
