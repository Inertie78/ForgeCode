# tests/benchmarks/agentic/test_prompt_sources.py

"""Tests pour prompt_sources (dette #8)."""

from __future__ import annotations

from forgecode.benchmarks.agentic.prompt_sources import (
    BenchPromptSource,
    ProdPromptSource,
)
from forgecode.benchmarks.agentic.roles import (
    CODER_SYSTEM_PROMPT,
    DEBUGGER_SYSTEM_PROMPT,
    PLANNER_SYSTEM_PROMPT,
    REVIEWER_SYSTEM_PROMPT,
    TESTER_FIX_SYSTEM_PROMPT,
    TESTER_SYSTEM_PROMPT,
)


# ---------------------------------------------------------------------------
# BenchPromptSource
# ---------------------------------------------------------------------------


class TestBenchPromptSource:
    def test_planner(self):
        assert BenchPromptSource().planner() == PLANNER_SYSTEM_PROMPT

    def test_coder(self):
        assert BenchPromptSource().coder() == CODER_SYSTEM_PROMPT

    def test_tester(self):
        assert BenchPromptSource().tester() == TESTER_SYSTEM_PROMPT

    def test_tester_fix(self):
        assert BenchPromptSource().tester_fix() == TESTER_FIX_SYSTEM_PROMPT

    def test_debugger(self):
        assert BenchPromptSource().debugger() == DEBUGGER_SYSTEM_PROMPT

    def test_reviewer(self):
        assert BenchPromptSource().reviewer() == REVIEWER_SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# ProdPromptSource
# ---------------------------------------------------------------------------


class TestProdPromptSource:
    def test_planner_loads_from_prod(self):
        prompt = ProdPromptSource().planner()
        assert prompt, "planner prod non chargé"
        assert prompt != PLANNER_SYSTEM_PROMPT, "devrait différer du bench"
        # Le prompt prod contient des marqueurs spécifiques
        assert "PLANNER" in prompt or "planner" in prompt.lower()

    def test_coder_loads_from_prod(self):
        prompt = ProdPromptSource().coder()
        assert prompt, "coder prod non chargé"
        # Le prompt prod edit_agent mentionne "CodingAgent" ou "code"
        assert "code" in prompt.lower() or "CodingAgent" in prompt

    def test_debugger_loads_from_prod(self):
        prompt = ProdPromptSource().debugger()
        assert prompt, "debugger prod non chargé"
        assert "Debugger" in prompt or "debug" in prompt.lower()

    def test_reviewer_loads_from_prod(self):
        prompt = ProdPromptSource().reviewer()
        assert prompt, "reviewer prod non chargé"
        assert "Reviewer" in prompt or "verdict" in prompt.lower()

    def test_tester_falls_back_to_bench(self):
        """Pas d'équivalent prod → fallback bench."""
        assert ProdPromptSource().tester() == TESTER_SYSTEM_PROMPT

    def test_tester_fix_falls_back_to_bench(self):
        """Pas d'équivalent prod → fallback bench."""
        assert ProdPromptSource().tester_fix() == TESTER_FIX_SYSTEM_PROMPT

    def test_cache(self):
        """Deux appels successifs → même objet en cache."""
        src = ProdPromptSource()
        p1 = src.planner()
        p2 = src.planner()
        assert p1 is p2, "devrait retourner la même string (cache)"


# ---------------------------------------------------------------------------
# Paramétrage via run_workflow
# ---------------------------------------------------------------------------


class TestWorkflowPromptSource:
    """Vérifie que run_workflow accepte prompt_source sans erreur."""

    def test_signature_accepts_prompt_source(self):
        import inspect

        from forgecode.benchmarks.agentic.workflow_llm import run_workflow

        sig = inspect.signature(run_workflow)
        assert "prompt_source" in sig.parameters

    def test_roles_accept_system_prompt(self):
        """Les run_* acceptent un system_prompt injectable."""
        import inspect

        from forgecode.benchmarks.agentic import roles

        for name in (
            "run_planner", "run_coder", "run_tester",
            "run_tester_fix", "run_debugger", "run_reviewer",
        ):
            fn = getattr(roles, name)
            sig = inspect.signature(fn)
            assert "system_prompt" in sig.parameters, (
                f"{name} n'accepte pas system_prompt"
            )
