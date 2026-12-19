# tests/core/planning/test_plan_targeting.py

"""Tests de plan_targeting.target_files (fonctions pures)."""

from __future__ import annotations

from forgecode.core.indexer import DependencyGraph, ProjectSummary
from forgecode.core.planning.plan import Plan, PlanStep
from forgecode.core.planning.plan_targeting import target_files


def _summary(known_files: tuple[str, ...]) -> ProjectSummary:
    """Construit un ProjectSummary minimal avec ``known_files``."""
    return ProjectSummary(
        root=".",
        file_count=len(known_files),
        languages={},
        entry_points=(),
        dependencies_internal=DependencyGraph(
            nodes=known_files, edges=(), cycles=()
        ),
        dependencies_external={},
        top_classes=(),
        top_functions=(),
    )


def _step(
    *,
    id: int = 0,
    tool: str = "edit_file",
    files: tuple[str, ...] = (),
) -> PlanStep:
    return PlanStep(
        id=id,
        description="test",
        files=files,
        symbols=(),
        depends_on=(),
        success_criteria="n/a",
        tool=tool,
    )


def _plan(steps: tuple[PlanStep, ...], is_complete: bool = True) -> Plan:
    return Plan(
        objective="test",
        steps=steps,
        is_complete=is_complete,
        rationale="test",
    )


def test_known_files_preserved() -> None:
    plan = _plan((_step(files=("a.py", "b.py")),))
    summary = _summary(("a.py", "b.py", "c.py"))
    result = target_files(plan, summary)
    assert result.steps[0].files == ("a.py", "b.py")


def test_unknown_files_filtered() -> None:
    plan = _plan((_step(files=("a.py", "unknown.py")),))
    summary = _summary(("a.py",))
    result = target_files(plan, summary)
    assert result.steps[0].files == ("a.py",)


def test_all_unknown_downgrades_plan() -> None:
    plan = _plan((_step(files=("unknown.py",)),))
    summary = _summary(("a.py",))
    result = target_files(plan, summary)
    assert result.is_complete is False


def test_creation_tool_not_filtered() -> None:
    plan = _plan((_step(tool="write_file", files=("new.py",)),))
    summary = _summary(("a.py",))
    result = target_files(plan, summary)
    assert result.steps[0].files == ("new.py",)
    assert result.is_complete is True


def test_creation_tool_prevents_downgrade() -> None:
    """Un plan avec un write_file n'est pas downgradé (bug #3)."""
    plan = _plan(
        (
            _step(id=0, tool="edit_file", files=("unknown.py",)),
            _step(id=1, tool="write_file", files=("new.py",)),
        )
    )
    summary = _summary(("a.py",))
    result = target_files(plan, summary)
    assert result.is_complete is True


def test_empty_known_files_returns_plan_unchanged() -> None:
    """Sans fichiers connus, le plan n'est pas modifié (early return)."""
    plan = _plan((_step(files=("a.py",)),))
    summary = _summary(())
    result = target_files(plan, summary)
    assert result == plan

def test_run_tests_with_uncreated_file_downgrades_plan() -> None:
    """run_tests sur fichier ni créé ni connu → downgrade."""
    plan = _plan(
        (
            _step(id=0, tool="write_file", files=("module.py",)),
            _step(id=1, tool="run_tests", files=("test_module.py",)),
        )
    )
    summary = _summary(("existing.py",))
    result = target_files(plan, summary)
    assert result.is_complete is False
    assert "run_tests references" in result.rationale


def test_run_tests_with_created_file_not_downgraded() -> None:
    """run_tests sur fichier créé par write_file → pas de downgrade."""
    plan = _plan(
        (
            _step(id=0, tool="write_file", files=("module.py",)),
            _step(id=1, tool="write_file", files=("test_module.py",)),
            _step(id=2, tool="run_tests", files=("test_module.py",)),
        )
    )
    summary = _summary(("existing.py",))
    result = target_files(plan, summary)
    assert result.is_complete is True


def test_run_tests_with_known_file_not_downgraded() -> None:
    """run_tests sur fichier connu du summary → pas de downgrade."""
    plan = _plan(
        (
            _step(id=0, tool="edit_file", files=("a.py",)),
            _step(id=1, tool="run_tests", files=("tests/test_a.py",)),
        )
    )
    summary = _summary(("a.py", "tests/test_a.py"))
    result = target_files(plan, summary)
    assert result.is_complete is True

def test_orphan_run_tests_downgrades_even_with_empty_summary() -> None:
    """run_tests orphelin sur workspace vide → downgrade (early return skip)."""
    plan = _plan(
        (
            _step(id=0, tool="write_file", files=("module.py",)),
            _step(id=1, tool="run_tests", files=("test_module.py",)),
        )
    )
    summary = _summary(())  # workspace vide → known_files vide
    result = target_files(plan, summary)
    assert result.is_complete is False
    assert "run_tests references" in result.rationale

def test_orphan_run_tests_rationale_has_marker() -> None:
    """Le downgrade orphan ajoute le préfixe [orphan_run_tests]."""
    plan = _plan(
        (
            _step(id=0, tool="write_file", files=("module.py",)),
            _step(id=1, tool="run_tests", files=("test_module.py",)),
        )
    )
    summary = _summary(("existing.py",))
    result = target_files(plan, summary)
    assert result.is_complete is False
    assert result.rationale.startswith("[orphan_run_tests] ")
