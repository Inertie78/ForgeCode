# core/planning/plan_targeting.py

"""Plan targeting — filter step files against known project files.

Extrait de ``autonomous_planner.py`` pour alléger le planner et
isoler la logique de filtrage dans des fonctions pures, testables
sans LLM ni planner.

Comportement :

- ``target_files(plan, summary)`` : retourne un nouveau ``Plan`` où
  chaque step voit ses ``files`` filtrés contre l'ensemble des
  fichiers connus du projet (``summary.dependencies_internal``).
- **Exception** : les tools de création (``write_file``,
  ``extract_to_file``) ne sont jamais filtrés — un ``write_file``
  sur un fichier inconnu est la création légitime d'un nouveau
  fichier (bug #3, ``initial_plan_incomplete``).
- Si **tous** les steps ne référencent que des fichiers inconnus
  (et qu'aucun n'est un tool de création), le plan est downgradé à
  ``is_complete=False`` (défense en profondeur).
- **Cohérence run_tests** : si un step ``run_tests`` référence un
  fichier qui n'est **ni créé par un step de création du même
  plan**, **ni connu du summary**, le plan est downgradé à
  ``is_complete=False``. Le LLM doit d'abord créer le fichier
  avant de le tester.
"""

from __future__ import annotations

from forgecode.core.indexer import ProjectSummary
from forgecode.core.planning.plan import Plan, PlanStep

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)

# Tools that CREATE a new file. Their ``files`` must NEVER be
# filtered: a write_file on an unknown path is the legitimate
# creation of a new file. Filtering it would downgrade every plan
# whose purpose is to create files (bug #3, initial_plan_incomplete).
_CREATION_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "extract_to_file",
})


def target_files(plan: Plan, summary: ProjectSummary) -> Plan:
    """Filter step ``files`` against the project's known files.

    Args:
        plan: The plan whose steps reference workspace files.
        summary: Project summary whose ``dependencies_internal``
            provides the set of known files (``nodes`` + edge
            endpoints).

    Returns:
        A new :class:`Plan`. Steps whose ``files`` all reference
        unknown files are emptied (unless they use a creation tool).
        If ALL steps are emptied and no creation step is present,
        ``is_complete`` is downgraded to ``False``.
        If any ``run_tests`` step references a file that is neither
        known nor created by a creation step of the same plan,
        ``is_complete`` is downgraded to ``False``.
    """
    known_files = _known_files_from_summary(summary)

    # Dans target_files, cas orphan run_tests (avant le early return) :
    if _has_orphan_run_tests(plan, known_files):
        logger.warning(
            "plan_targeting: run_tests references a file that is "
            "not created by a creation step and not known in the "
            "summary → downgrading is_complete"
        )
        return Plan(
            objective=plan.objective,
            steps=plan.steps,
            is_complete=False,
            rationale=(
                "[orphan_run_tests] "
                + plan.rationale
                + " (run_tests references a file that is not created "
                "by any creation step and not known to the indexer; "
                "plan downgraded to incomplete)"
            ),
        )

    if not known_files:
        return plan

    if _has_orphan_run_tests(plan, known_files):
        logger.warning(
            "plan_targeting: run_tests references a file that is "
            "not created by a creation step and not known in the "
            "summary → downgrading is_complete"
        )
        return Plan(
            objective=plan.objective,
            steps=plan.steps,
            is_complete=False,
            rationale=(
                plan.rationale
                + " (run_tests references a file that is not "
                "created by any creation step and not known to "
                "the indexer; plan downgraded to incomplete)"
            ),
        )

    filtered_steps: list[PlanStep] = []
    empty_after_filter = 0
    creation_steps = 0
    for step in plan.steps:
        new_step, is_empty, is_creation = _filter_one_step(
            step, known_files
        )
        filtered_steps.append(new_step)
        if is_empty:
            empty_after_filter += 1
        if is_creation:
            creation_steps += 1

    if not _should_downgrade(plan, empty_after_filter, creation_steps):
        return Plan(
            objective=plan.objective,
            steps=tuple(filtered_steps),
            is_complete=plan.is_complete,
            rationale=plan.rationale,
        )

    logger.warning(
        "plan_targeting: all %d step(s) referenced unknown "
        "files; downgrading is_complete to False",
        len(plan.steps),
    )

    return Plan(
        objective=plan.objective,
        steps=tuple(filtered_steps),
        is_complete=False,
        rationale=(
            plan.rationale
            + " (all proposed files are unknown to the indexer; "
            "plan downgraded to incomplete)"
        ),
    )


def _has_orphan_run_tests(
    plan: Plan,
    known_files: set[str],
) -> bool:
    """True si un step ``run_tests`` référence un fichier orphelin.

    Un fichier est « orphelin » s'il est référencé dans un step
    ``run_tests`` mais qu'il n'est :

    - **ni créé** par un step de création (``write_file``,
      ``extract_to_file``) du même plan, ET
    - **ni connu** du summary (fichier existant du projet).

    Dans ce cas, le ``run_tests`` échouera (fichier absent) et le
    plan doit être downgradé pour forcer une révision.
    """
    created = {
        f
        for s in plan.steps
        if s.tool in _CREATION_TOOLS
        for f in s.files
    }
    for s in plan.steps:
        if s.tool == "run_tests":
            for f in s.files:
                if f not in created and f not in known_files:
                    return True
    return False


def _filter_one_step(
    step: PlanStep,
    known_files: set[str],
) -> tuple[PlanStep, bool, bool]:
    """Filtre un step unique.

    Returns:
        (new_step, is_empty_after_filter, is_creation)
    """
    is_creation = step.tool in _CREATION_TOOLS
    if is_creation:
        kept = step.files
    else:
        kept = tuple(f for f in step.files if f in known_files)
    is_empty = bool(step.files) and not kept and not is_creation
    new_step = PlanStep(
        id=step.id,
        type=step.type,
        tool=step.tool,
        args=step.args,
        description=step.description,
        files=kept,
        symbols=step.symbols,
        depends_on=step.depends_on,
        success_criteria=step.success_criteria,
    )
    return new_step, is_empty, is_creation


def _should_downgrade(
    plan: Plan,
    empty_after_filter: int,
    creation_steps: int,
) -> bool:
    """True si le plan doit être downgradé à is_complete=False.

    Bug #3 : ne downgrade QUE si aucun step de création n'est présent.
    """
    return (
        plan.is_complete
        and empty_after_filter == len(plan.steps)
        and len(plan.steps) > 0
        and creation_steps == 0
    )


def _known_files_from_summary(summary: ProjectSummary) -> set[str]:
    """Return every path that appears in the internal dep graph.

    Uses both ``nodes`` and ``edges``: ``nodes`` is the exhaustive
    set of indexed files, ``edges`` is the subset that happens to
    have an internal dependency. A project whose modules are only
    connected by relative imports (or not connected at all) still
    has ``nodes`` populated even when ``edges`` is empty.
    """
    graph = summary.dependencies_internal
    known: set[str] = set(graph.nodes)
    for src, dst in graph.edges:
        known.add(src)
        known.add(dst)
    return known


__all__ = ["target_files"]
