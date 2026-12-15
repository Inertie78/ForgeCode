# tests/core/planning/test_autonomous_planner_target_files.py

"""Tests pour AutonomousPlanner._target_files (bug #3).

Vérifie que les steps de création (write_file, extract_to_file)
ne sont PAS filtrés et ne déclenchent PAS de downgrade
is_complete=False.
"""

from __future__ import annotations

from typing import cast

from forgecode.core.indexer import ProjectSummary
from forgecode.core.planning.autonomous_planner import (
    AutonomousPlanner,
    _CREATION_TOOLS,
)
from forgecode.core.planning.plan import Plan, PlanStep


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------

class _FakeGraph:
    def __init__(self, nodes: set[str], edges: list[tuple[str, str]]):
        self.nodes = nodes
        self.edges = edges


class _FakeSummary:
    """Fake structurel de ``ProjectSummary``.

    Le typage ``ProjectSummary`` exige un objet réel (dataclass avec
    champs typés). Pour tester ``_target_files`` sans dépendre de
    l'instanciation complète, on utilise ``cast`` dans les helpers.
    """

    def __init__(self, nodes: set[str]):
        self.dependencies_internal = _FakeGraph(nodes, [])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _plan(*steps: PlanStep, is_complete: bool = True) -> Plan:
    return Plan(
        objective="test",
        steps=tuple(steps),
        is_complete=is_complete,
        rationale="",
    )


def _step(
    step_id: int,
    tool: str,
    files: tuple[str, ...] = (),
) -> PlanStep:
    """Construit un PlanStep de test."""
    return PlanStep(
        id=step_id,
        type="edit",
        tool=tool,
        args={},
        description="test step",
        files=files,
        symbols=(),
        depends_on=(),
        success_criteria="",
    )


def _summary(*known: str) -> ProjectSummary:
    """Fake casté en ``ProjectSummary`` pour satisfaire Pyright."""
    return cast(ProjectSummary, _FakeSummary(set(known)))


# ---------------------------------------------------------------------------
# Bug #3 : write_file sur fichier inconnu ne downgrade plus
# ---------------------------------------------------------------------------

class TestWriteFilePreserved:
    def test_write_file_unknown_not_filtered(self) -> None:
        """write_file sur fichier inconnu → files préservés."""
        plan = _plan(_step(1, "write_file", ("hello.txt",)))
        summary = _summary("existing.py")  # hello.txt pas dans l'index

        result = AutonomousPlanner._target_files(plan, summary)

        assert result.steps[0].files == ("hello.txt",)
        assert result.is_complete is True

    def test_write_file_unknown_no_downgrade(self) -> None:
        """Un write_file seul ne déclenche pas de downgrade."""
        plan = _plan(_step(1, "write_file", ("new_file.py",)))
        summary = _summary()  # aucun fichier connu

        result = AutonomousPlanner._target_files(plan, summary)

        assert result.is_complete is True

    def test_extract_to_file_unknown_not_filtered(self) -> None:
        """extract_to_file sur fichier inconnu → files préservés."""
        plan = _plan(_step(1, "extract_to_file", ("extracted.py",)))
        summary = _summary()

        result = AutonomousPlanner._target_files(plan, summary)

        assert result.steps[0].files == ("extracted.py",)
        assert result.is_complete is True

    def test_mixed_plan_with_creation_no_downgrade(self) -> None:
        """Plan avec 1 edit_file inconnu + 1 write_file → pas de downgrade."""
        plan = _plan(
            _step(1, "edit_file", ("unknown.py",)),
            _step(2, "write_file", ("new.py",)),
        )
        summary = _summary("existing.py")

        result = AutonomousPlanner._target_files(plan, summary)

        # Le downgrade ne s'applique pas car il y a un write_file
        assert result.is_complete is True


# ---------------------------------------------------------------------------
# edit_file sur fichier inconnu reste filtré (comportement attendu)
# ---------------------------------------------------------------------------

class TestEditFileStillFiltered:
    def test_edit_file_unknown_filtered(self) -> None:
        """edit_file sur fichier inconnu → files filtrés (vide)."""
        plan = _plan(_step(1, "edit_file", ("unknown.py",)))
        summary = _summary("existing.py")

        result = AutonomousPlanner._target_files(plan, summary)

        assert result.steps[0].files == ()
        # Le downgrade s'applique car tous les steps sont édits sans fichier
        assert result.is_complete is False

    def test_edit_file_known_preserved(self) -> None:
        """edit_file sur fichier connu → files préservés."""
        plan = _plan(_step(1, "edit_file", ("existing.py",)))
        summary = _summary("existing.py")

        result = AutonomousPlanner._target_files(plan, summary)

        assert result.steps[0].files == ("existing.py",)
        assert result.is_complete is True

    def test_edit_file_plus_known_no_downgrade(self) -> None:
        """Un edit_file connu + un edit_file inconnu → pas de downgrade."""
        plan = _plan(
            _step(1, "edit_file", ("existing.py",)),
            _step(2, "edit_file", ("unknown.py",)),
        )
        summary = _summary("existing.py")

        result = AutonomousPlanner._target_files(plan, summary)

        # Pas de downgrade car un step a un fichier connu
        assert result.is_complete is True
        assert result.steps[0].files == ("existing.py",)
        assert result.steps[1].files == ()


# ---------------------------------------------------------------------------
# Robustesse
# ---------------------------------------------------------------------------

class TestRobustness:
    def test_empty_known_files(self) -> None:
        """Aucun fichier connu → plan retourné tel quel."""
        plan = _plan(_step(1, "edit_file", ("x.py",)))
        summary = _summary()

        result = AutonomousPlanner._target_files(plan, summary)

        assert result is plan

    def test_creation_tools_constant(self) -> None:
        """_CREATION_TOOLS contient les tools attendus."""
        assert "write_file" in _CREATION_TOOLS
        assert "extract_to_file" in _CREATION_TOOLS
