# agents/orchestrator/planner_flow/run_tests_injection.py

"""Inject an automatic ``run_tests`` step after any edit.

This is the deterministic complement to the bug #1 AST veto:
the reviewer rejects a ``write_file`` with missing imports, but
without an explicit ``run_tests`` in the plan, the agent has no
signal to know whether its fix actually works. This module closes
the loop by injecting ``run_tests`` right after the edit and before
the automatic review step.

Design:
    - Pure function (no side effects beyond logging).
    - Idempotent: if a ``run_tests`` step is already present, do
      nothing.
    - Conditional: only injects if the plan contains at least one
      edit step AND at least one test file (bug B fix: without a
      test file, run_tests would return NO_TESTS and trigger the
      debugger uselessly).
    - Can be disabled via ``FORGECODE_DISABLE_AUTO_RUN_TESTS=1``.
"""

from __future__ import annotations

import os
from typing import Any

from forgecode.core.logger import LoggerManager

from .review_injection import plan_has_edit_step

logger = LoggerManager.get_logger(__name__)


_EDIT_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "edit_file",
    "generate_patch_from_instructions",
    "extract_to_file",
    "auto_refactor",
})

_RUN_TESTS_STEP_TYPE = "test"
_RUN_TESTS_TOOL = "run_tests"


# ---------------------------------------------------------------------------
# PLAN INSPECTION
# ---------------------------------------------------------------------------


def plan_has_run_tests_step(plan: dict[str, Any]) -> bool:
    """Return True if the plan already contains a ``run_tests`` step."""
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    return any(
        isinstance(s, dict)
        and s.get("type") == _RUN_TESTS_STEP_TYPE
        and s.get("tool") == _RUN_TESTS_TOOL
        for s in steps
    )


def _is_test_path(f: str) -> bool:
    """True si ``f`` ressemble à un fichier de test.

    Détecte :
        - préfixe ``test_`` (``test_calculator.py``)
        - suffixe ``_test.py`` (``calculator_test.py``)
        - présence dans un dossier ``tests/`` (``tests/test_x.py``)
        - présence dans un dossier ``tests\\`` (``tests\\test_x.py``)
    """
    return (
        f.startswith("test_")
        or f.endswith("_test.py")
        or f.startswith("tests/")
        or f.startswith("tests\\")
        or "/tests/" in f
        or "\\tests\\" in f
    )


def _plan_expects_tests(plan: dict[str, Any]) -> bool:
    """True si le plan mentionne au moins un fichier de test.

    Regarde à la fois ``step["files"]`` (liste) et ``step["path"]``
    (chemin unique). Les deux sont utilisés par les steps réels,
    donc on vérifie les deux pour être robuste.
    """
    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False
    for step in steps:
        if not isinstance(step, dict):
            continue
        # 1. Vérifier step["files"] (liste)
        files = step.get("files") or []
        if isinstance(files, list):
            for f in files:
                if isinstance(f, str) and _is_test_path(f):
                    return True
        # 2. Vérifier step["path"] (chemin unique)
        path = step.get("path")
        if isinstance(path, str) and _is_test_path(path):
            return True
    return False

def _find_last_edit_index(steps: list[Any]) -> int | None:
    """Return the index of the last edit step, or None if none."""
    last = None
    for i, step in enumerate(steps):
        if (
            isinstance(step, dict)
            and step.get("tool") in _EDIT_TOOLS
        ):
            last = i
    return last


def _find_review_index(steps: list[Any]) -> int | None:
    """Return the index of the first review step, or None."""
    for i, step in enumerate(steps):
        if isinstance(step, dict) and step.get("type") == "review":
            return i
    return None


# ---------------------------------------------------------------------------
# RUN_TESTS INJECTION
# ---------------------------------------------------------------------------


def inject_run_tests(plan: dict[str, Any]) -> dict[str, Any]:
    """Inject a ``run_tests`` step after the last edit and before review.

    A ``run_tests`` step is injected only if:
        - ``FORGECODE_DISABLE_AUTO_RUN_TESTS`` is not set to "1".
        - The plan contains at least one edit step.
        - The plan does not already contain a ``run_tests`` step.
        - The plan mentions at least one test file (bug B).
    """
    if os.environ.get("FORGECODE_DISABLE_AUTO_RUN_TESTS") == "1":
        return plan

    if not plan_has_edit_step(plan):
        return plan

    if plan_has_run_tests_step(plan):
        return plan

    # Bug B : n'injecter que si le plan prévoit des tests.
    if not _plan_expects_tests(plan):
        return plan

    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return plan

    last_edit_index = _find_last_edit_index(steps)
    if last_edit_index is None:
        return plan

    review_index = _find_review_index(steps)

    insert_index = last_edit_index + 1
    if review_index is not None and review_index >= insert_index:
        insert_index = review_index

    run_tests_step: dict[str, Any] = {
        "type": _RUN_TESTS_STEP_TYPE,
        "tool": _RUN_TESTS_TOOL,
        "description": "Run tests after edit (auto-injected)",
    }

    new_steps = list(steps)
    new_steps.insert(insert_index, run_tests_step)

    new_plan = dict(plan)
    new_plan["steps"] = new_steps

    logger.info(
        "🔍 [PLANNER_FLOW] Injected run_tests step at index %d "
        "(after last edit, before review=%s)",
        insert_index,
        review_index,
    )

    return new_plan


__all__ = ["inject_run_tests", "plan_has_run_tests_step"]
