# tests/benchmarks/agentic/test_workflow_orch.py
"""Tests de benchmarks.agentic.workflow_orch."""

from __future__ import annotations

import pytest

from forgecode.benchmarks.agentic.workflow_orch import (
    find_solution_in_workspace,
    build_orchestrator,
    run_workflow_orch,
)


# ---------------------------------------------------------------------------
# BOOTSTRAP
# ---------------------------------------------------------------------------


class TestBuildOrchestrator:
    def test_agents_use_lazy_llm_not_str(self):
        """Les agents doivent utiliser des LazyLLM (proxy), pas un str."""
        orch = build_orchestrator()

        # config.llm peut être None (lazy loading)
        assert orch.config.llm is None

        # Mais chaque agent doit avoir un LazyLLM
        from forgecode.models.core.lazy_llm import LazyLLM

        planner_llm = orch.components.agents["planner"].llm
        assert isinstance(planner_llm, LazyLLM)
        assert not isinstance(planner_llm, str)

    def test_raises_if_no_current_model(self, monkeypatch):
        """build_orchestrator doit échouer clairement si pas de modèle courant."""
        class FakeManager:
            def get_current(self):
                return None

            def get(self, name):
                raise AssertionError(
                    "get() ne doit pas être appelé si get_current() est None"
                )

        monkeypatch.setattr(
            "forgecode.benchmarks.agentic.workflow_orch.bootstrap.load_models_from_config",
            lambda path: FakeManager(),
        )
        with pytest.raises(RuntimeError, match="No current model configured"):
            build_orchestrator()

    def test_graceful_fallback_if_model_not_loadable(self, monkeypatch):
        """
        Avec le lazy loading, build_orchestrator ne raise plus si le
        modèle est introuvable — il crée l'orchestrateur avec des
        agents sans LLM (fallback gracieux). L'erreur surviendrait
        à l'usage réel, mais ici on vérifie qu'aucune exception
        n'est levée au build.
        """
        class FakeManager:
            def get_current(self):
                return "missing-model"

            def get(self, name):
                return None

        monkeypatch.setattr(
            "forgecode.benchmarks.agentic.workflow_orch.bootstrap.load_models_from_config",
            lambda path: FakeManager(),
        )

        # Ne doit PAS lever — lazy loading + fallback gracieux
        orch = build_orchestrator()
        assert orch is not None

# ---------------------------------------------------------------------------
# EXTRACTION
# ---------------------------------------------------------------------------


class TestFindSolutionInWorkspace:
    def test_returns_solution_py_if_contains_function(self, tmp_path):
        """Cas 1 : solution.py contient la fonction → retourné."""
        (tmp_path / "solution.py").write_text(
            "def fibonacci(n):\n    return n\n", encoding="utf-8"
        )
        result = find_solution_in_workspace(
            tmp_path, function_name="fibonacci"
        )
        assert "def fibonacci" in result

    def test_returns_function_named_file(self, tmp_path):
        """Cas 2 : workspace/fibonacci.py contient fibonacci → retourné."""
        (tmp_path / "fibonacci.py").write_text(
            "def fibonacci(n):\n    return n\n", encoding="utf-8"
        )
        result = find_solution_in_workspace(
            tmp_path, function_name="fibonacci"
        )
        assert "def fibonacci" in result

    def test_returns_task_named_file(self, tmp_path):
        """Cas 3 : workspace/{task_id}.py → retourné."""
        (tmp_path / "my_task.py").write_text(
            "def foo():\n    return 42\n", encoding="utf-8"
        )
        result = find_solution_in_workspace(
            tmp_path, task_id="my_task"
        )
        assert "def foo" in result

    def test_fallback_scans_root_py(self, tmp_path):
        """Cas 4 : scan non-récursif à la racine."""
        (tmp_path / "other.py").write_text(
            "def foo():\n    return 42\n", encoding="utf-8"
        )
        result = find_solution_in_workspace(
            tmp_path, function_name="foo"
        )
        assert "def foo" in result

    def test_does_not_scan_subdirs(self, tmp_path):
        """Vérifie que rglob n'est PAS utilisé (pas de scan récursif)."""
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        (subdir / "hidden.py").write_text(
            "def hidden():\n    return 1\n", encoding="utf-8"
        )
        result = find_solution_in_workspace(
            tmp_path, function_name="hidden"
        )
        assert result == ""

    def test_returns_empty_if_nothing_found(self, tmp_path):
        """Cas 5 : échec explicite, pas de fallback."""
        (tmp_path / "unrelated.py").write_text(
            "def bar():\n    return 1\n", encoding="utf-8"
        )
        result = find_solution_in_workspace(
            tmp_path, function_name="nonexistent"
        )
        assert result == ""

    def test_does_not_return_unrelated_py(self, tmp_path):
        """Un .py sans la fonction ne doit pas être retourné."""
        (tmp_path / "unrelated.py").write_text(
            "def bar():\n    return 1\n", encoding="utf-8"
        )
        result = find_solution_in_workspace(
            tmp_path, function_name="foo"
        )
        assert result == ""

    def test_prefers_solution_py_over_other(self, tmp_path):
        """solution.py a priorité sur les autres .py."""
        (tmp_path / "solution.py").write_text(
            "def foo():\n    return 'solution'\n", encoding="utf-8"
        )
        (tmp_path / "other.py").write_text(
            "def foo():\n    return 'other'\n", encoding="utf-8"
        )
        result = find_solution_in_workspace(
            tmp_path, function_name="foo"
        )
        assert "solution" in result


# ---------------------------------------------------------------------------
# CLEANUP
# ---------------------------------------------------------------------------


class TestRunWorkflowOrchCleanup:
    async def test_cleans_up_created_files(self, tmp_path):
        """Les fichiers créés par l'orchestrateur sont nettoyés après."""
        from tests.benchmarks.agentic.conftest import FakeOrchestrator

        workspace = tmp_path / "workspace"
        workspace.mkdir()

        orchestrator = FakeOrchestrator(
            code="def fibonacci(n):\n    return n\n",
            workspace_root=workspace,
        )

        task = {
            "id": "fibonacci",
            "description": "Write fibonacci",
            "expected": {"function_name": "fibonacci"},
        }

        await run_workflow_orch(orchestrator, task)

        # Le fichier solution.py écrit par le fake doit avoir été nettoyé
        assert not (workspace / "solution.py").exists()

    async def test_preserves_preexisting_files(self, tmp_path):
        """Les fichiers préexistants ne sont pas supprimés."""
        from tests.benchmarks.agentic.conftest import FakeOrchestrator

        workspace = tmp_path / "workspace"
        workspace.mkdir()
        (workspace / "preexisting.py").write_text(
            "# existing\n", encoding="utf-8"
        )

        orchestrator = FakeOrchestrator(
            code="def fibonacci(n):\n    return n\n",
            workspace_root=workspace,
        )

        task = {
            "id": "fibonacci",
            "description": "Write fibonacci",
            "expected": {"function_name": "fibonacci"},
        }

        await run_workflow_orch(orchestrator, task)

        # Le fichier préexistant doit être préservé
        assert (workspace / "preexisting.py").exists()
