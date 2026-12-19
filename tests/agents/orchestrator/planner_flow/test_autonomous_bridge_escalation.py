# tests/agents/orchestrator/planner_flow/test_autonomous_bridge_escalation.py

"""Tests pour _incomplete_reason (bug #3).

Vérifie la distinction entre edit_unknown_file et
initial_plan_incomplete.
"""

from __future__ import annotations

from forgecode.agents.orchestrator.planner_flow.autonomous_bridge import (
    _incomplete_reason,
    _EDIT_TOOLS,
)
from forgecode.core.planning.plan import Plan, PlanStep


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _plan(*steps: PlanStep) -> Plan:
    return Plan(
        objective="test",
        steps=tuple(steps),
        is_complete=False,
        rationale="test",
    )


def _step(id: int, tool: str | None, files: tuple[str, ...] = ()) -> PlanStep:
    return PlanStep(
        id=id,
        type="edit",
        tool=tool,
        args={},
        description="test",
        files=files,
        symbols=(),
        depends_on=(),
        success_criteria="",
    )


# ---------------------------------------------------------------------------
# Bug #3 : distinction des messages d'escalade
# ---------------------------------------------------------------------------

class TestIncompleteReason:
    def test_edit_file_without_file_gives_edit_unknown_file(self) -> None:
        """edit_file sans files → edit_unknown_file."""
        plan = _plan(_step(1, "edit_file", ()))
        assert _incomplete_reason(plan) == "edit_unknown_file"

    def test_ast_edit_without_file_gives_edit_unknown_file(self) -> None:
        """ast_edit sans files → edit_unknown_file."""
        plan = _plan(_step(1, "ast_edit", ()))
        assert _incomplete_reason(plan) == "edit_unknown_file"

    def test_write_file_without_file_gives_initial_plan_incomplete(
        self,
    ) -> None:
        """write_file sans files → initial_plan_incomplete (pas edit)."""
        plan = _plan(_step(1, "write_file", ()))
        assert _incomplete_reason(plan) == "initial_plan_incomplete"

    def test_no_steps_gives_initial_plan_incomplete(self) -> None:
        """Plan vide → initial_plan_incomplete."""
        plan = _plan()
        assert _incomplete_reason(plan) == "initial_plan_incomplete"

    def test_mixed_edit_and_write_gives_edit_unknown_file(self) -> None:
        """edit_file sans files + write_file → edit_unknown_file (priorité edit)."""
        plan = _plan(
            _step(1, "edit_file", ()),
            _step(2, "write_file", ("new.py",)),
        )
        assert _incomplete_reason(plan) == "edit_unknown_file"

    def test_orphan_run_tests_marker_gives_orphan_run_tests(self) -> None:
        """rationale avec [orphan_run_tests] → orphan_run_tests."""
        plan = Plan(
            objective="test",
            steps=(_step(1, "write_file", ("a.py",)),),
            is_complete=False,
            rationale="[orphan_run_tests] test (run_tests references ...)",
        )
        assert _incomplete_reason(plan) == "orphan_run_tests"


    def test_orphan_run_tests_marker_priority_over_edit(self) -> None:
        """[orphan_run_tests] prime sur edit_unknown_file."""
        plan = Plan(
            objective="test",
            steps=(_step(1, "edit_file", ()),),
            is_complete=False,
            rationale="[orphan_run_tests] test",
        )
        assert _incomplete_reason(plan) == "orphan_run_tests"


# ---------------------------------------------------------------------------
# Constante _EDIT_TOOLS
# ---------------------------------------------------------------------------

class TestEditToolsConstant:
    def test_edit_tools_contains_expected(self) -> None:
        assert "edit_file" in _EDIT_TOOLS
        assert "ast_edit" in _EDIT_TOOLS

    def test_write_file_not_in_edit_tools(self) -> None:
        """write_file n'est PAS dans _EDIT_TOOLS (c'est une création)."""
        assert "write_file" not in _EDIT_TOOLS
