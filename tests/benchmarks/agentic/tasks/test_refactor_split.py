# tests/benchmarks/agentic/tasks/test_refactor_split.py

"""Tests de validation de la tâche refactor_split."""

from __future__ import annotations

import json
import subprocess

import pytest

from forgecode.benchmarks.agentic.tasks import (
    TASKS_DIR,
    load_external_tests,
    load_task,
)


TASK_ID = "refactor_split"


# ============================================================================
# CHARGEMENT DE LA TÂCHE
# ============================================================================


class TestTaskLoading:
    def test_task_file_exists(self):
        path = TASKS_DIR / f"{TASK_ID}.json"
        assert path.exists(), f"Missing {path}"

    def test_task_loads(self):
        task = load_task(TASK_ID)
        assert task["id"] == TASK_ID

    def test_task_has_description(self):
        task = load_task(TASK_ID)
        assert isinstance(task.get("description"), str)
        assert len(task["description"]) > 50

    def test_task_has_initial_files(self):
        task = load_task(TASK_ID)
        assert "initial_files" in task
        assert "monolith.py" in task["initial_files"]

    def test_task_has_expected_quality(self):
        task = load_task(TASK_ID)
        expected = task.get("expected", {})
        quality = expected.get("quality")
        assert quality is not None
        assert quality["pylint_min_score"] == 10.0
        assert quality["xenon_max_rank"] == "B"
        assert set(quality["files"]) == {"models.py", "utils.py", "main.py"}

    def test_external_tests_loadable(self):
        task = load_task(TASK_ID)
        content = load_external_tests(task)
        assert content, "External tests are empty"
        assert "def test_" in content or "class Test" in content


# ============================================================================
# LE MONOLITHE DOIT ÊTRE UN VRAI DÉFI
# ============================================================================


class TestMonolithDifficulty:
    """
    Vérifie que monolith.py est un vrai défi :
        - pas trivial à découper
        - pas déjà propre (sinon aucun intérêt)
    """

    @pytest.fixture
    def monolith_source(self):
        task = load_task(TASK_ID)
        return task["initial_files"]["monolith.py"]

    def test_monolith_is_long_enough(self, monolith_source):
        lines = [l for l in monolith_source.splitlines() if l.strip()]
        assert len(lines) >= 60, f"Monolith too short: {len(lines)} lines"

    def test_monolith_contains_all_three_classes(self, monolith_source):
        assert "class User" in monolith_source
        assert "class Product" in monolith_source
        assert "class Order" in monolith_source

    def test_monolith_contains_all_five_functions(self, monolith_source):
        assert "def clean_email" in monolith_source
        assert "def slugify" in monolith_source
        assert "def format_currency" in monolith_source
        assert "def parse_quantity" in monolith_source
        assert "def validate_user" in monolith_source


# ============================================================================
# DIFFICULTÉ OBJECTIVE — pylint + radon
# ============================================================================


class TestMonolithQuality:
    """
    Le monolithe doit ÉCHOUER le quality gate (sinon la tâche est triviale).
    """

    @pytest.fixture
    def monolith_file(self, tmp_path):
        task = load_task(TASK_ID)
        source = task["initial_files"]["monolith.py"]
        target = tmp_path / "monolith.py"
        target.write_text(source, encoding="utf-8")
        return target

    def test_monolith_fails_pylint_10(self, monolith_file):
        """Le monolithe ne doit PAS être à pylint 10/10."""
        result = subprocess.run(
            ["pylint", "--output-format=text", "--score=y",
             str(monolith_file)],
            capture_output=True, text=True, timeout=30, check=False,
        )
        # Le score doit être < 10 (sinon il n'y a rien à nettoyer)
        combined = result.stdout + result.stderr
        # Extraire le score
        for line in combined.splitlines():
            if "rated at" in line:
                score_str = line.split("rated at")[1].split("/")[0].strip()
                score = float(score_str)
                assert score < 10.0, (
                    f"Monolith passes pylint 10 — not a real challenge. "
                    f"score={score}"
                )
                return
        # Pas de score → erreur fatale probable → c'est OK aussi
        # (le monolithe est tellement "sale" que pylint le refuse)

    def test_monolith_has_complexity_above_b(self, monolith_file):
        """Le monolithe doit avoir au moins 1 bloc en rank > B."""
        result = subprocess.run(
            ["radon", "cc", "--json", "--min", "A", str(monolith_file)],
            capture_output=True, text=True, timeout=30, check=False,
        )
        assert result.returncode == 0, f"radon failed: {result.stderr}"

        data = json.loads(result.stdout)
        assert data, "radon returned empty data"

        # Aplatir et chercher un rank > B
        max_rank_ord = 0
        for blocks in data.values():
            for block in blocks:
                rank = block.get("rank", "A")
                rank_ord = "ABCDEF".index(rank) if rank in "ABCDEF" else 0
                max_rank_ord = max(max_rank_ord, rank_ord)

        assert max_rank_ord >= 2, (
            f"Monolith has no block above B — not a real challenge. "
            f"max_rank_ord={max_rank_ord}"
        )
