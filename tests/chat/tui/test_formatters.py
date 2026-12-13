# tests/chat/tui/test_formatters.py

"""Tests des formatters (render_*)."""
from __future__ import annotations

from forgecode.chat.tui.context import ContextSnapshot
from prompt_toolkit.formatted_text import FormattedText

from forgecode.chat.tui.events.formatters import (
    render_banner,
    render_escalated,
    render_evaluation,
    render_loop_completed,
    render_memory,
    render_patch,
    render_plan,
    render_step_completed,
    render_step_started,
    render_system,
    render_user,
)


def _text(ft: FormattedText) -> str:
    """Convertit un FormattedText en string (ignore les handlers)."""
    return "".join(t[1] for t in ft)


class _FakePlan:
    def __init__(self) -> None:
        self.objective = "create hello.txt"
        self.steps = [
            _FakeStep("edit", "write_file", "Écrire"),
            _FakeStep("test", "run_tests", "Vérifier"),
            _FakeStep("finish", "finish", "Terminer"),
        ]


class _FakeStep:
    def __init__(self, type_: str, tool: str, desc: str) -> None:
        self.type = type_
        self.tool = tool
        self.description = desc


class _FakeResult:
    def __init__(self, sat: bool = True, iters: int = 1) -> None:
        self.final_satisfied = sat
        self.iterations = iters
        self.escalation_reason = "" if sat else "max_iterations"


def test_render_banner_contains_title():
    text = _text(render_banner())
    assert "ForgeCode" in text
    assert "TUI" in text


def test_render_user_contains_text():
    text = _text(render_user("hello"))
    assert "VOUS" in text
    assert "hello" in text


def test_render_system_contains_text():
    text = _text(render_system("test system"))
    assert "test system" in text


def test_render_plan_contains_objective_and_steps():
    plan = _FakePlan()
    text = _text(render_plan(plan))
    assert "create hello.txt" in text
    assert "Écrire" in text
    assert "Vérifier" in text
    assert "3 steps" in text


def test_render_step_started():
    text = _text(render_step_started(0, "edit", "write_file"))
    assert "STEP 1" in text
    assert "edit" in text
    assert "write_file" in text


def test_render_step_completed_ok():
    text = _text(render_step_completed(1, True))
    assert "STEP 2" in text
    assert "ok" in text


def test_render_step_completed_fail():
    text = _text(render_step_completed(2, False))
    assert "STEP 3" in text
    assert "ÉCHEC" in text


def test_render_patch():
    text = _text(render_patch("workspace/foo.txt", "+ hello"))
    assert "PATCH" in text
    assert "workspace/foo.txt" in text
    assert "+ hello" in text


def test_render_evaluation_satisfied():
    text = _text(render_evaluation(True, "all tests pass", 0.95))
    assert "SATISFAIT" in text
    assert "0.95" in text
    assert "all tests pass" in text


def test_render_evaluation_failed():
    text = _text(render_evaluation(False, "missing file", 0.2))
    assert "NON SATISFAIT" in text
    assert "missing file" in text


def test_render_memory():
    text = _text(render_memory("rec_abc"))
    assert "mémoire" in text
    assert "rec_abc" in text


def test_render_loop_completed_success():
    result = _FakeResult(sat=True, iters=2)
    text = _text(render_loop_completed(result))
    assert "RUN TERMINÉ" in text
    assert "itérations" in text
    assert "2" in text


def test_render_loop_completed_failure():
    result = _FakeResult(sat=False, iters=10)
    text = _text(render_loop_completed(result))
    assert "RUN ÉCHOUÉ" in text
    assert "max_iterations" in text


def test_render_escalated():
    text = _text(render_escalated("max_iterations", 10))
    assert "ESCALADE" in text
    assert "10" in text
    assert "max_iterations" in text


def test_render_banner_with_state_contains_suggestions():
    """La bannière enrichie contient des suggestions."""
    from forgecode.chat.tui.layout.status_bar import UIState

    state = UIState()
    text = _text(render_banner(state))
    assert "/files" in text
    assert "/model current" in text
    assert "Suggestions" in text


def test_render_banner_with_state_shows_mode():
    """La bannière enrichie affiche le mode courant."""
    from forgecode.chat.tui.layout.status_bar import UIState

    state = UIState(mode="react")
    text = _text(render_banner(state))
    assert "react" in text


def test_render_banner_suggestions_react_mode():
    """En mode react, la suggestion est /mode autonomous."""
    from forgecode.chat.tui.layout.status_bar import UIState

    state = UIState(mode="react")
    text = _text(render_banner(state))
    assert "/mode autonomous" in text


def test_render_banner_suggestions_autonomous_mode():
    """En mode autonomous, la suggestion est /mode react."""
    from forgecode.chat.tui.layout.status_bar import UIState

    state = UIState(mode="autonomous")
    text = _text(render_banner(state))
    assert "/mode react" in text


def test_render_banner_no_state_legacy():
    """Sans state, la bannière par défaut (rétrocompat)."""
    text = _text(render_banner())
    assert "ForgeCode" in text
    assert "/help" in text
    assert "Suggestions" not in text


def test_banner_with_context() -> None:
    """Bannière avec contexte affiche les suggestions dynamiques."""
    from forgecode.chat.tui.layout.status_bar import UIState

    state = UIState(mode="autonomous", budget_max=10)
    context = ContextSnapshot(
        tests_failed=3,
        git_modified=2,
        workspace_languages={"python": 12},
        memory_records=8,
        git_branch="main",  # ← AJOUT
    )
    ft = render_banner(state, context)
    text = _text(ft)
    assert "3 test(s)" in text
    assert "2 fichier(s)" in text
    assert "Git :" in text
    assert "main" in text


def test_banner_fallback_no_context() -> None:
    """Bannière sans contexte garde les suggestions statiques (P1)."""
    from forgecode.chat.tui.layout.status_bar import UIState

    state = UIState(mode="autonomous")
    ft = render_banner(state)
    text = _text(ft)
    assert "/files" in text
    assert "/model current" in text
