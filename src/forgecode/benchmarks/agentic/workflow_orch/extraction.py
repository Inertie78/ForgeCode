# benchmarks/agentic/workflow_orch/extraction.py

"""Extraction du code produit par l'orchestrateur (mono + multi-fichiers)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.agentic.scorer import WorkflowStep
from forgecode.core.logger import LoggerManager


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS DE LECTURE
# ---------------------------------------------------------------------------


def _safe_read(path: Path) -> str:
    """Lit un fichier, retourne "" en cas d'erreur."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        logger.warning("Cannot read %s: %s", path, exc)
        return ""


def _contains_definition(
    content: str,
    function_name: str,
    class_name: str,
) -> bool:
    """Vérifie si le contenu contient la fonction/classe attendue."""
    if function_name and f"def {function_name}" in content:
        return True
    if class_name and f"class {class_name}" in content:
        return True
    return not function_name and not class_name


def _try_file(
    path: Path,
    function_name: str,
    class_name: str,
) -> Optional[str]:
    """Retourne le contenu si le fichier contient la définition attendue."""
    if not path.is_file():
        return None
    content = _safe_read(path)
    if content and _contains_definition(content, function_name, class_name):
        return content
    return None


def _candidate_paths(
    workspace: Path,
    function_name: str,
    class_name: str,
    task_id: str,
) -> list[Path]:
    """Construit la liste ordonnée des chemins candidats canoniques."""
    candidates: list[Path] = [workspace / "solution.py"]
    if function_name:
        candidates.append(workspace / f"{function_name}.py")
    if task_id:
        candidates.append(workspace / f"{task_id}.py")
    return candidates


# ---------------------------------------------------------------------------
# EXTRACTION — MONO-FICHIER
# ---------------------------------------------------------------------------


def find_solution_in_workspace(
    workspace: Path,
    function_name: str = "",
    class_name: str = "",
    task_id: str = "",
) -> str:
    """
    Cherche le code produit par l'orchestrateur dans le workspace.

    Cascade stricte (pas de fallback sur le plus récent) :
        1. workspace/solution.py                (canonique)
        2. workspace/{function_name}.py         (nom de fonction)
        3. workspace/{task_id}.py               (nom de tâche)
        4. Scan non-récursif : .py à la racine qui contient
           def {function_name} ou class {class_name}
        5. Échec explicite : retourne "" + log un warning
    """
    if not workspace.exists():
        logger.warning("Workspace does not exist: %s", workspace)
        return ""

    # Tentatives 1-3 : chemins canoniques
    for candidate in _candidate_paths(
        workspace, function_name, class_name, task_id
    ):
        content = _try_file(candidate, function_name, class_name)
        if content is not None:
            return content

    # Tentative 4 : scan non-récursif des .py à la racine
    if function_name or class_name:
        for py_file in sorted(workspace.glob("*.py")):
            content = _try_file(py_file, function_name, class_name)
            if content is not None:
                return content

    logger.warning(
        "No solution found in workspace=%s for function=%r class=%r task=%r",
        workspace, function_name, class_name, task_id,
    )
    return ""


# ---------------------------------------------------------------------------
# EXTRACTION — MULTI-FICHIERS
# ---------------------------------------------------------------------------


def find_all_files_in_workspace(
    workspace: Path,
) -> dict[str, str]:
    """
    Collecte TOUS les fichiers .py du workspace (non-récursif).

    Utile pour les tâches multi-fichiers (refactor_split, etc.)
    où le code produit est réparti sur plusieurs fichiers.

    Returns:
        dict {nom_fichier: contenu}. Vide si aucun .py trouvé.
        Les fichiers non lisibles sont silencieusement ignorés.
    """
    if not workspace.exists():
        logger.warning("Workspace does not exist: %s", workspace)
        return {}

    files: dict[str, str] = {}
    for py_file in sorted(workspace.glob("*.py")):
        if not py_file.is_file():
            continue
        content = _safe_read(py_file)
        if content:
            files[py_file.name] = content

    if not files:
        logger.warning("No .py files found in workspace=%s", workspace)

    return files


def _format_multi_files_for_scoring(files: dict[str, str]) -> str:
    """
    Concatène les fichiers multi-fichiers en une string lisible
    pour le scoring (le scorer analyse du texte).
    """
    parts = []
    for name in sorted(files.keys()):
        parts.append(f"# === {name} ===\n{files[name]}")
    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# EXTRACTION — ORCHESTRÉE (mono vs multi)
# ---------------------------------------------------------------------------


@dataclass
class _ExtractionResult:
    """
    Résultat de l'extraction du code produit par l'orchestrateur.

    Invariant : soit `error` est défini (et les autres champs sont
    vides), soit `code_step` est défini (jamais None).
    """

    code: str = ""
    extra_files: Optional[dict[str, str]] = None
    code_step: Optional[WorkflowStep] = None
    error: Optional[str] = None


def _extract_solution(
    workspace: Path,
    task: dict[str, Any],
    task_id: str,
) -> _ExtractionResult:
    """
    Extrait le code produit : mode multi-fichiers en priorité,
    fallback mono-fichier.

    Returns:
        _ExtractionResult avec code/extra_files/code_step
        OU error si rien trouvé.
    """
    expected = task.get("expected", {}) or {}
    function_name = expected.get("function_name", "")
    class_name = expected.get("class_name", "")

    # Essai 1 : mode multi-fichiers
    multi_files = find_all_files_in_workspace(workspace)
    if multi_files:
        logger.info(
            "🔍 [BENCH] Multi-fichiers détecté : %d fichier(s) — %s",
            len(multi_files), list(multi_files.keys()),
        )
        return _ExtractionResult(
            code="",
            extra_files=multi_files,
            code_step=WorkflowStep(
                "coder",
                code=_format_multi_files_for_scoring(multi_files),
            ),
        )

    # Essai 2 : mono-fichier (comportement historique)
    code = find_solution_in_workspace(
        workspace,
        function_name=function_name,
        class_name=class_name,
        task_id=task_id,
    )
    if not code:
        return _ExtractionResult(
            error="Aucun code produit par l'orchestrateur",
        )

    return _ExtractionResult(
        code=code,
        extra_files=None,
        code_step=WorkflowStep("coder", code=code),
    )
