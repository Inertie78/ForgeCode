# tests/benchmarks/agentic/test_workflow_llm.py

"""Tests de benchmarks.agentic.workflow_llm (avec FakeLLM déterministe)."""

from __future__ import annotations

from typing import Any, Optional

import pytest

from models.core import CompletionRequest, CompletionResponse
from benchmarks.agentic.workflow_llm import (
    WorkflowResult,
    run_workflow,
)


# ---------------------------------------------------------------------------
# FAKE LLM
# ---------------------------------------------------------------------------


class FakeLLM:
    """
    Faux LLM déterministe : retourne des réponses préparées à l'avance,
    dans l'ordre où complete() est appelé.
    """

    def __init__(self, responses: list[str], model_name: str = "fake"):
        from models.core import LLMConfig

        self._responses = list(responses)
        self._call_index = 0
        self.config = LLMConfig(model_name=model_name)

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        if self._call_index >= len(self._responses):
            raise RuntimeError(
                f"FakeLLM exhausted: {self._call_index + 1} calls, "
                f"{len(self._responses)} responses"
            )
        text = self._responses[self._call_index]
        self._call_index += 1
        return CompletionResponse(text=text)

    @property
    def n_calls(self) -> int:
        return self._call_index


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------


GOOD_CODE = (
    'def fibonacci(n: int) -> int:\n'
    '    """Retourne le n-ième nombre de Fibonacci."""\n'
    "    if n < 2:\n"
    "        return n\n"
    "    a, b = 0, 1\n"
    "    for _ in range(n):\n"
    "        a, b = b, a + b\n"
    "    return a\n"
)

GOOD_TESTS = (
    "from solution import fibonacci\n"
    "def test_0(): assert fibonacci(0) == 0\n"
    "def test_1(): assert fibonacci(1) == 1\n"
    "def test_10(): assert fibonacci(10) == 55\n"
)

BAD_CODE = "def fibonacci(n):\n    return 999\n"

BAD_TESTS = (
    "from solution import fibonacci\n"
    "def test_10(): assert fibonacci(10) == 55\n"
)

GOOD_REVIEW = '{"verdict": "ok", "comment": "clean"}'
BAD_REVIEW = '{"verdict": "ko", "comment": "bad"}'

TASK = {
    "id": "fibonacci",
    "description": "Écrire fibonacci(n)",
    "expected": {
        "function_name": "fibonacci",
        "test_file": "tests/test_fibonacci.py",
        "min_tests": 3,
    },
}


# ---------------------------------------------------------------------------
# CAS NOMINAUX
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_perfect_run_no_debugger():
    """
    planner → coder → tester → sandbox OK → reviewer.
    Le debugger ne doit PAS être appelé.
    """
    llm = FakeLLM([
        "1. Écrire fibonacci\n2. Tester",   # planner
        GOOD_CODE,                           # coder
        GOOD_TESTS,                          # tester
        GOOD_REVIEW,                         # reviewer
    ])
    result = await run_workflow(llm, TASK)

    assert isinstance(result, WorkflowResult)
    assert result.error is None
    assert result.task_id == "fibonacci"
    assert result.score.success_final is True
    assert result.score.reviewer_verdict == "ok"
    # planner + coder + tester + reviewer = 4 appels, pas de debugger
    assert llm.n_calls == 4
    assert len(result.steps) == 4


@pytest.mark.asyncio
async def test_one_debug_attempt():
    """
    coder produit du mauvais code → sandbox échoue → debugger corrige
    → sandbox OK → reviewer.
    """
    llm = FakeLLM([
        "1. Écrire fibonacci",  # planner
        BAD_CODE,                # coder
        BAD_TESTS,               # tester
        GOOD_CODE,               # debugger (1ʳᵉ tentative)
        GOOD_REVIEW,             # reviewer
    ])
    result = await run_workflow(llm, TASK)

    assert result.error is None
    assert result.score.success_final is True
    assert result.score.errors_found_total >= 1
    assert result.score.errors_fixed_total >= 1
    assert llm.n_calls == 5


@pytest.mark.asyncio
async def test_early_stop_after_success():
    """
    Le debugger ne doit pas être rappelé après que la sandbox passe.
    """
    llm = FakeLLM([
        "plan",
        BAD_CODE,
        GOOD_TESTS,
        GOOD_CODE,     # debugger réussit du premier coup
        GOOD_REVIEW,   # reviewer
        # pas de 2ᵉ debugger attendu
    ])
    result = await run_workflow(llm, TASK, max_debug_attempts=5)

    assert result.error is None
    assert result.score.success_final is True
    # planner(1) + coder(1) + tester(1) + debugger(1) + reviewer(1) = 5
    assert llm.n_calls == 5


@pytest.mark.asyncio
async def test_max_debug_attempts_exhausted():
    """
    Le debugger échoue N fois → workflow s'arrête après N tentatives.
    """
    llm = FakeLLM([
        "plan",
        BAD_CODE,
        BAD_TESTS,
        BAD_CODE,  # debug 1
        BAD_CODE,  # debug 2
        BAD_REVIEW,
    ])
    result = await run_workflow(llm, TASK, max_debug_attempts=2)

    assert result.error is None
    assert result.score.success_final is False
    # planner(1) + coder(1) + tester(1) + debugger(2) + reviewer(1) = 6
    assert llm.n_calls == 6
    assert result.score.errors_found_total >= 2


# ---------------------------------------------------------------------------
# REVIEWER
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_reviewer_called_even_on_failure():
    """
    Le reviewer doit être appelé même quand la sandbox échoue.
    """
    llm = FakeLLM([
        "plan",
        BAD_CODE,
        BAD_TESTS,
        BAD_REVIEW,   # reviewer (appelé malgré échec)
    ])
    result = await run_workflow(llm, TASK, max_debug_attempts=0)

    assert result.score.success_final is False
    assert result.score.reviewer_verdict == "ko"
    assert llm.n_calls == 4


@pytest.mark.asyncio
async def test_reviewer_disagrees_with_sandbox():
    """
    Reviewer dit 'ko' alors que la sandbox passe → désaccord détecté.
    """
    llm = FakeLLM([
        "plan",
        GOOD_CODE,
        GOOD_TESTS,
        BAD_REVIEW,   # reviewer dit ko alors que ça passe
    ])
    result = await run_workflow(llm, TASK)

    assert result.score.success_final is True
    assert result.score.reviewer_verdict == "ko"
    assert result.score.reviewer_agrees_with_sandbox is False


# ---------------------------------------------------------------------------
# GESTION D'ERREUR
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_llm_exhausted_captured_in_error():
    """
    Si le FakeLLM n'a plus de réponses, l'erreur est capturée dans
    WorkflowResult.error, pas propagée.
    """
    llm = FakeLLM(["plan"])  # une seule réponse, il en faut plus
    result = await run_workflow(llm, TASK)

    assert result.error is not None
    assert "FakeLLM exhausted" in result.error
    assert result.score.success_final is False


@pytest.mark.asyncio
async def test_empty_task_id():
    llm = FakeLLM([
        "plan",
        GOOD_CODE,
        GOOD_TESTS,
        GOOD_REVIEW,
    ])
    task = {"description": "test", "expected": {}}
    result = await run_workflow(llm, task)
    assert result.task_id == "unknown"


# ---------------------------------------------------------------------------
# SÉRIALISATION
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_to_dict_roundtrip():
    llm = FakeLLM([
        "plan",
        GOOD_CODE,
        GOOD_TESTS,
        GOOD_REVIEW,
    ])
    result = await run_workflow(llm, TASK)
    d = result.to_dict()

    assert set(d.keys()) == {"task_id", "score", "steps", "error"}
    assert d["task_id"] == "fibonacci"
    assert d["error"] is None
    assert isinstance(d["score"], dict)
    assert isinstance(d["steps"], list)
    assert len(d["steps"]) == 4


# ---------------------------------------------------------------------------
# initial_code
# ---------------------------------------------------------------------------


INITIAL_CODE = "def add(a: int, b: int) -> int:\n    return a - b\n"

BUG_FIX_TASK = {
    "id": "bug_fix",
    "description": "Corrige add",
    "initial_code": INITIAL_CODE,
    "expected": {"function_name": "add", "min_tests": 2},
}

FIXED_CODE = (
    'def add(a: int, b: int) -> int:\n'
    '    """Additionne deux entiers."""\n'
    "    return a + b\n"
)

FIXED_TESTS = (
    "from solution import add\n"
    "def test_1(): assert add(1, 2) == 3\n"
    "def test_2(): assert add(-1, 1) == 0\n"
)


class CapturingLLM:
    """FakeLLM qui capture les prompts reçus (pour vérifier leur contenu)."""

    def __init__(self, responses: list[str], model_name: str = "fake"):
        from models.core import LLMConfig

        self._responses = list(responses)
        self._call_index = 0
        self.prompts: list[str] = []
        self.config = LLMConfig(model_name=model_name)

    async def complete(self, request):
        from models.core import CompletionResponse

        # Capture le contenu utilisateur
        for msg in request.messages:
            if msg["role"] == "user":
                self.prompts.append(msg["content"])

        text = self._responses[self._call_index]
        self._call_index += 1
        return CompletionResponse(text=text)


@pytest.mark.asyncio
async def test_planner_receives_initial_code():
    llm = CapturingLLM([
        "plan",
        FIXED_CODE,
        FIXED_TESTS,
        GOOD_REVIEW,
    ])
    await run_workflow(llm, BUG_FIX_TASK)
    # Le prompt du planner (1er appel) doit contenir le code initial
    assert INITIAL_CODE in llm.prompts[0]


@pytest.mark.asyncio
async def test_coder_receives_initial_code():
    llm = CapturingLLM([
        "plan",
        FIXED_CODE,
        FIXED_TESTS,
        GOOD_REVIEW,
    ])
    await run_workflow(llm, BUG_FIX_TASK)
    # Le prompt du coder (2e appel) doit contenir le code initial
    assert INITIAL_CODE in llm.prompts[1]


@pytest.mark.asyncio
async def test_no_initial_code_scratch_prompt():
    llm = CapturingLLM([
        "plan",
        GOOD_CODE,
        GOOD_TESTS,
        GOOD_REVIEW,
    ])
    await run_workflow(llm, TASK)  # TASK n'a pas initial_code
    # Aucun prompt ne doit contenir "Code existant"
    assert all("Code existant" not in p for p in llm.prompts)


@pytest.mark.asyncio
async def test_bug_fix_workflow_full():
    llm = CapturingLLM([
        "plan",
        FIXED_CODE,
        FIXED_TESTS,
        GOOD_REVIEW,
    ])
    result = await run_workflow(llm, BUG_FIX_TASK)
    assert result.error is None
    assert result.score.success_final is True
    assert result.task_id == "bug_fix"


# ---------------------------------------------------------------------------
# Debugger : reçoit les tests, ne les modifie pas
# ---------------------------------------------------------------------------


class CapturingDebuggerLLM:
    """Capture les prompts ET permet de compter les appels par rôle."""

    def __init__(self, responses: list[str], model_name: str = "fake"):
        from models.core import LLMConfig

        self._responses = list(responses)
        self._call_index = 0
        self.prompts: list[str] = []
        self.config = LLMConfig(model_name=model_name)

    async def complete(self, request):
        from models.core import CompletionResponse

        for msg in request.messages:
            if msg["role"] == "user":
                self.prompts.append(msg["content"])

        text = self._responses[self._call_index]
        self._call_index += 1
        return CompletionResponse(text=text)


BAD_TESTS_DEBUG = (
    "from solution import fibonacci\n"
    "def test_10(): assert fibonacci(10) == 55\n"
)

BAD_CODE_DEBUG = "def fibonacci(n):\n    return 999\n"


@pytest.mark.asyncio
async def test_debugger_receives_tests():
    """Le debugger doit recevoir le code ET les tests."""
    llm = CapturingDebuggerLLM([
        "plan",              # planner
        BAD_CODE_DEBUG,      # coder
        BAD_TESTS_DEBUG,     # tester
        GOOD_CODE,           # debugger
        GOOD_REVIEW,         # reviewer
    ])
    await run_workflow(llm, TASK)

    # Le 4e appel (index 3) est le debugger : son prompt doit contenir
    # les tests ET le code
    debugger_prompt = llm.prompts[3]
    assert "Tests :" in debugger_prompt
    assert "from solution import fibonacci" in debugger_prompt
    assert "Code :" in debugger_prompt


@pytest.mark.asyncio
async def test_debugger_does_not_modify_tests():
    """Les tests finaux doivent être IDENTIQUES aux tests initiaux."""
    llm = CapturingDebuggerLLM([
        "plan",
        BAD_CODE_DEBUG,
        BAD_TESTS_DEBUG,
        GOOD_CODE,           # debugger (retourne du code)
        GOOD_REVIEW,
    ])
    result = await run_workflow(llm, TASK)

    # Récupérer les tests initiaux (étape tester)
    tester_step = next(s for s in result.steps if s.step_name == "tester")
    # Le debugger ne modifie pas les tests : pas d'étape tester après
    # Vérifier qu'aucune étape debugger ne contient "from solution import"
    for step in result.steps:
        if step.step_name == "debugger":
            # Le code du debugger ne doit PAS contenir d'import de test
            assert "from solution import" not in step.code
    # Et le tester initial est intact
    assert "from solution import fibonacci" in tester_step.code
