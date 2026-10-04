# tests/benchmarks/agentic/test_workflow_llm.py

"""Tests de benchmarks.agentic.workflow_llm (avec SmartFakeLLM)."""

from __future__ import annotations

import pytest

from forgecode.benchmarks.agentic.workflow_llm import (
    WorkflowResult,
    run_workflow,
)
from tests.benchmarks.agentic.conftest import (
    DEFAULT_CODE,
    DEFAULT_REVIEW,
    DEFAULT_TESTS,
    SmartFakeLLM,
)


# ---------------------------------------------------------------------------
# TÂCHES DE TEST
# ---------------------------------------------------------------------------

GOOD_CODE = DEFAULT_CODE
GOOD_TESTS = DEFAULT_TESTS
GOOD_REVIEW = DEFAULT_REVIEW

BAD_CODE = "def fibonacci(n):\n    return 999\n"

# Doit VRAIMENT échouer (999 ≠ 55)
BAD_TESTS = (
    "from solution import fibonacci\n"
    "def test_wrong(): assert fibonacci(10) == 999\n"
)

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
    Pas de tester_fix, pas de debugger.
    """
    llm = SmartFakeLLM()
    result = await run_workflow(llm, TASK)

    assert isinstance(result, WorkflowResult)
    assert result.error is None
    assert result.task_id == "fibonacci"
    assert result.score.success_final is True
    assert result.score.reviewer_verdict == "ok"

    # Le workflow parfait appelle : planner, coder, tester, reviewer
    assert llm.calls_for("planner") == 1
    assert llm.calls_for("coder") == 1
    assert llm.calls_for("tester") == 1
    assert llm.calls_for("reviewer") == 1
    assert llm.calls_for("tester_fix") == 0
    assert llm.calls_for("debugger") == 0


@pytest.mark.asyncio
async def test_tester_fix_called_when_sandbox_fails():
    """
    coder OK + tester KO → sandbox échoue → tester_fix corrige.
    Le debugger ne doit pas être appelé.
    """
    llm = SmartFakeLLM(tests=BAD_TESTS, tester_fix_tests=GOOD_TESTS)
    result = await run_workflow(llm, TASK)

    assert result.error is None
    assert result.score.success_final is True
    assert llm.calls_for("tester_fix") == 1
    # Le code était bon, pas besoin de debugger
    assert llm.calls_for("debugger") == 0


@pytest.mark.asyncio
async def test_one_debug_attempt():
    """
    coder KO + tester OK → sandbox échoue → tester_fix échoue →
    debugger corrige.
    """
    llm = SmartFakeLLM(
        code=BAD_CODE,
        debugger_code=GOOD_CODE,
    )
    result = await run_workflow(llm, TASK)

    assert result.error is None
    assert result.score.success_final is True
    # tester_fix est appelé (car sandbox échoue au 1er passage)
    assert llm.calls_for("tester_fix") == 1
    # debugger appelé une fois
    assert llm.calls_for("debugger") == 1


@pytest.mark.asyncio
async def test_early_stop_after_success():
    """
    Une fois que la sandbox passe, plus de debugger.
    """
    llm = SmartFakeLLM(code=BAD_CODE, debugger_code=GOOD_CODE)
    result = await run_workflow(llm, TASK, max_debug_attempts=5)

    assert result.error is None
    assert result.score.success_final is True
    # Un seul debugger (celui qui a réussi)
    assert llm.calls_for("debugger") == 1


@pytest.mark.asyncio
async def test_max_debug_attempts_exhausted():
    """
    Le debugger échoue N fois → workflow s'arrête après N tentatives.
    """
    llm = SmartFakeLLM(code=BAD_CODE, debugger_code=BAD_CODE)
    result = await run_workflow(llm, TASK, max_debug_attempts=2)

    assert result.error is None
    assert result.score.success_final is False
    # Le debugger est appelé exactement 2 fois
    assert llm.calls_for("debugger") == 2
    # Le reviewer est appelé quand même
    assert llm.calls_for("reviewer") == 1


# ---------------------------------------------------------------------------
# REVIEWER
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_reviewer_called_even_on_failure():
    """Le reviewer doit être appelé même quand la sandbox échoue."""
    llm = SmartFakeLLM(
        code=BAD_CODE,
        review=BAD_REVIEW,
    )
    result = await run_workflow(llm, TASK, max_debug_attempts=0)

    assert result.score.success_final is False
    assert result.score.reviewer_verdict == "ko"
    assert llm.calls_for("reviewer") == 1


@pytest.mark.asyncio
async def test_reviewer_disagrees_with_sandbox():
    """Reviewer dit 'ko' alors que la sandbox passe → désaccord."""
    llm = SmartFakeLLM(review=BAD_REVIEW)
    result = await run_workflow(llm, TASK)

    assert result.score.success_final is True
    assert result.score.reviewer_verdict == "ko"
    assert result.score.reviewer_agrees_with_sandbox is False
    assert result.score.reviewer_false_negative is True


@pytest.mark.asyncio
@pytest.mark.asyncio
async def test_reviewer_receives_tests():
    """Le reviewer doit recevoir le code ET les tests."""
    llm = SmartFakeLLM()
    await run_workflow(llm, TASK)

    # Le dernier prompt est celui du reviewer
    reviewer_prompt = llm.prompts[-1]
    assert "Code :" in reviewer_prompt
    assert "Tests LLM :" in reviewer_prompt
    assert "Résultat tests externes :" in reviewer_prompt


# ---------------------------------------------------------------------------
# DEBUGGER
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_debugger_receives_tests():
    """Le debugger doit recevoir le code ET les tests."""
    llm = SmartFakeLLM(code=BAD_CODE, debugger_code=BAD_CODE)
    await run_workflow(llm, TASK, max_debug_attempts=1)

    # On cherche le prompt du debugger dans tous les prompts
    debugger_prompts = [
        p for p in llm.prompts
        if "Code :" in p and "Tests :" in p and "Erreur :" in p
    ]
    assert len(debugger_prompts) >= 1
    assert "from solution import fibonacci" in debugger_prompts[0]


@pytest.mark.asyncio
async def test_debugger_does_not_modify_tests():
    """Les tests finaux doivent être identiques aux tests initiaux."""
    llm = SmartFakeLLM(code=BAD_CODE, debugger_code=GOOD_CODE)
    result = await run_workflow(llm, TASK)

    # Aucune étape "debugger" ne doit contenir "from solution import"
    for step in result.steps:
        if step.step_name == "debugger":
            assert "from solution import" not in step.code


# ---------------------------------------------------------------------------
# GESTION D'ERREUR
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_empty_task_id():
    llm = SmartFakeLLM()
    task = {"description": "test", "expected": {}}
    result = await run_workflow(llm, task)
    assert result.task_id == "unknown"


@pytest.mark.asyncio
async def test_to_dict_roundtrip():
    llm = SmartFakeLLM()
    result = await run_workflow(llm, TASK)
    d = result.to_dict()

    assert set(d.keys()) == {"task_id", "score", "steps", "error"}
    assert d["task_id"] == "fibonacci"
    assert d["error"] is None
    assert isinstance(d["score"], dict)
    assert isinstance(d["steps"], list)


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


@pytest.mark.asyncio
async def test_planner_receives_initial_code():
    llm = SmartFakeLLM()
    await run_workflow(llm, BUG_FIX_TASK)

    # Le 1er prompt (planner) doit contenir le code initial
    assert INITIAL_CODE in llm.prompts[0]


@pytest.mark.asyncio
async def test_coder_receives_initial_code():
    llm = SmartFakeLLM()
    await run_workflow(llm, BUG_FIX_TASK)

    # Le 2e prompt (coder) doit contenir le code initial
    assert INITIAL_CODE in llm.prompts[1]


@pytest.mark.asyncio
async def test_no_initial_code_scratch_prompt():
    llm = SmartFakeLLM()
    await run_workflow(llm, TASK)

    assert all("Code existant" not in p for p in llm.prompts)
