# tests/core/agent/test_autonomous_loop.py

"""Tests E2E pour :class:`AutonomousLoop` (bloc 34, chantier 1).

Pattern D36 : fake ``client_factory`` en mémoire (bloc 7), pas de
mock ChromaDB. LLM mocké via un ``FakeLLM`` (D-LLM-1) qui retourne
des réponses déterministes dérivées de l'objectif.

Scénarios couverts (brief 34.1) :
- Objectif simple → 1 itération, satisfait
- Objectif complexe → 2-3 itérations, satisfait
- Objectif impossible → escalade après K=3
- Budget dépassé (temps, itérations, tokens)
- Trace structurée par itération
- ``plan_history`` et ``evaluation_history`` cohérents
- Mémoire procédurale alimentée
"""

from __future__ import annotations


from forgecode.memory.procedural import ProceduralMemory

from pathlib import Path
from typing import Any, cast
from unittest.mock import MagicMock

import pytest

from forgecode.core.agent import AutonomousLoop, Budget, LoopResult

from forgecode.core.planning.evaluation import EvaluationResult
from forgecode.core.planning.plan import Plan, PlanStep

from forgecode.memory.plan_record import PlanRecord


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """Workspace minimal avec un fichier ``*.py`` (pour le fingerprint)."""
    src = tmp_path / "src" / "forgecode"
    src.mkdir(parents=True)
    (src / "fake.py").write_text("# fake\n")
    return tmp_path


@pytest.fixture
def simple_plan() -> Plan:
    return Plan(
        objective="add a test for foo",
        steps=(
            PlanStep(
                id=1,
                description="Write the test",
                files=("tests/test_foo.py",),
                symbols=(),
                depends_on=(),
                success_criteria="pytest passes",
            ),
        ),
        is_complete=True,
        rationale="Simple one-step plan.",
    )


@pytest.fixture
def simple_evaluation() -> EvaluationResult:
    return EvaluationResult(
        satisfied=True,
        reasons=("all tests pass",),
        confidence=0.95,
        examples_run=(),
    )


@pytest.fixture
def failing_evaluation() -> EvaluationResult:
    return EvaluationResult(
        satisfied=False,
        reasons=("test_foo.py does not exist",),
        confidence=0.2,
        examples_run=(),
    )


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class FakeLLM:
    """LLM factice — retourne une réponse scriptée (D-LLM-1)."""

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[Any] = []

    def build_request(self, **kwargs: Any) -> dict[str, Any]:
        return kwargs

    async def complete(self, request: dict[str, Any]) -> Any:
        self.calls.append(request)
        if not self._responses:
            raise RuntimeError("FakeLLM: no more scripted responses")
        text = self._responses.pop(0)

        class _Response:
            def __init__(self, text: str) -> None:
                self.text = text
                self.usage = None

        return _Response(text)


class FakePlanner:
    """Planner factice — ``plan()`` retourne un plan scripté."""

    def __init__(self, plan: Plan) -> None:
        self._plan = plan
        self.plan_calls: list[tuple[str, Path]] = []

    async def plan(self, objective: str, workspace: Path) -> Plan:
        self.plan_calls.append((objective, workspace))
        return self._plan


class FakeEvaluator:
    """Evaluator factice — ``evaluate()`` retourne un verdict scripté."""

    def __init__(self, result: EvaluationResult) -> None:
        self._result = result
        self.evaluate_calls: list[dict[str, Any]] = []

    async def evaluate(self, **kwargs: Any) -> EvaluationResult:
        self.evaluate_calls.append(kwargs)
        return self._result


class FakeMemory:
    """Mémoire factice — ``remember()`` enregistre les records."""

    def __init__(self) -> None:
        self.records: list[PlanRecord] = []

    async def remember(self, record: PlanRecord) -> None:
        self.records.append(record)


class FakeOrchestrator:
    """Orchestrateur factice — ``build_autonomous_context`` + ``run_iteration``
    délégué via ``run_iteration`` patché."""

    def __init__(self) -> None:
        self.llm = FakeLLM([])
        self.config = MagicMock()
        self.config.workspace_root = "/tmp/workspace"
        self.state = MagicMock()

    def build_autonomous_context(self, objective: str) -> Any:
        ctx = MagicMock()
        ctx.user_input = objective
        return ctx


# ---------------------------------------------------------------------------
# Tests unitaires (briques pures)
# ---------------------------------------------------------------------------


def test_budget_defaults() -> None:
    b = Budget()
    assert b.max_iterations == 10
    assert b.max_seconds == 600
    assert b.max_tokens == 100_000


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_iterations": 0},
        {"max_seconds": 0},
        {"max_tokens": 0},
        {"max_iterations": -1},
    ],
)
def test_budget_rejects_non_positive(kwargs: dict[str, int]) -> None:
    with pytest.raises(ValueError):
        Budget(**kwargs)


def test_loop_result_is_frozen() -> None:
    result = LoopResult(
        objective="o",
        iterations=1,
        final_satisfied=True,
    )
    with pytest.raises(Exception):  # FrozenInstanceError
        result.iterations = 2  # type: ignore[misc]


def test_loop_result_defaults() -> None:
    result = LoopResult(
        objective="o", iterations=0, final_satisfied=False
    )
    assert not result.plan_history
    assert not result.evaluation_history
    assert result.escalation_reason == ""


@pytest.mark.parametrize(
    ("iteration", "elapsed", "tokens", "expected"),
    [
        (1, 0.0, 0, True),
        (10, 0.0, 0, False),         # max_iterations atteint
        (5, 600.0, 0, False),        # max_seconds atteint
        (5, 0.0, 100_000, False),    # max_tokens atteint
        (10, 600.0, 100_000, False), # tout atteint
    ],
)
def test_should_continue(
    iteration: int, elapsed: float, tokens: int, expected: bool
) -> None:
    loop = AutonomousLoop(
        planner=MagicMock(),
        evaluator=MagicMock(),
        memory=MagicMock(),
        orchestrator=MagicMock(),
        budget=Budget(max_iterations=10, max_seconds=600, max_tokens=100_000),
    )
    assert loop._should_continue(
        iteration=iteration,
        elapsed_seconds=elapsed,
        tokens_used=tokens,
    ) is expected


def test_count_tokens_exact() -> None:
    loop = AutonomousLoop(
        planner=MagicMock(), evaluator=MagicMock(), memory=MagicMock(),
        orchestrator=MagicMock(), budget=Budget(),
    )
    assert loop._count_tokens({"token_usage": 1234}) == 1234


def test_count_tokens_estimated() -> None:
    loop = AutonomousLoop(
        planner=MagicMock(), evaluator=MagicMock(), memory=MagicMock(),
        orchestrator=MagicMock(), budget=Budget(),
    )
    meta = {"prompt": "a" * 400, "response": "b" * 400}
    # 800 chars / 4 = 200 tokens
    assert loop._count_tokens(meta) == 200


# ---------------------------------------------------------------------------
# Tests E2E
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_simple_objective_one_iteration_satisfied(
    workspace: Path, simple_plan: Plan, simple_evaluation: EvaluationResult,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Objectif simple → 1 itération, satisfait, mémoire alimentée."""
    memory = FakeMemory()
    loop = _make_loop(
        workspace=workspace,
        plan=simple_plan,
        evaluation=simple_evaluation,
        memory=memory,
        monkeypatch=monkeypatch,
    )
    result = await loop.run("add a test for foo", workspace)
    assert result.final_satisfied is True
    assert result.iterations == 1
    assert len(result.plan_history) == 1
    assert len(result.evaluation_history) == 1
    assert len(memory.records) == 1
    assert memory.records[0].outcome == "success"
    assert memory.records[0].objective == "add a test for foo"


@pytest.mark.asyncio
async def test_complex_objective_two_iterations(
    workspace: Path, simple_plan: Plan, simple_evaluation: EvaluationResult,
    failing_evaluation: EvaluationResult, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Objectif complexe → 2 itérations (échec puis succès)."""
    memory = FakeMemory()
    loop = _make_loop_with_sequence(
        workspace=workspace,
        plans=[simple_plan, simple_plan],
        evaluations=[failing_evaluation, simple_evaluation],
        memory=memory,
        monkeypatch=monkeypatch,
    )
    result = await loop.run("complex", workspace)
    assert result.final_satisfied is True
    assert result.iterations == 2
    assert len(result.plan_history) == 2
    assert len(result.evaluation_history) == 2
    # Mémoire : seule la 2ᵉ itération (succès) est mémorisée.
    assert len(memory.records) == 1


@pytest.mark.asyncio
async def test_impossible_objective_escalates(
    workspace: Path, simple_plan: Plan, failing_evaluation: EvaluationResult,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Objectif impossible → escalade du bridge (K=3 épuisé)."""
    memory = FakeMemory()
    loop = _make_loop_with_escalation(
        workspace=workspace,
        plan=simple_plan,
        evaluation=failing_evaluation,
        escalation_reason="max_revisions_exceeded",
        memory=memory,
        monkeypatch=monkeypatch,
    )
    result = await loop.run("impossible", workspace)
    assert result.final_satisfied is False
    assert result.escalation_reason == "max_revisions_exceeded"
    assert len(memory.records) == 0  # jamais mémorisé


@pytest.mark.asyncio
async def test_budget_max_seconds_exceeded(
    workspace: Path, simple_plan: Plan, failing_evaluation: EvaluationResult,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Budget temps dépassé → escalade après la 1ʳᵉ itération."""
    loop = _make_loop(
        workspace=workspace,
        plan=simple_plan,
        evaluation=failing_evaluation,
        memory=FakeMemory(),
        monkeypatch=monkeypatch,
        budget=Budget(max_iterations=10, max_seconds=1, max_tokens=100_000),
        elapsed_override=2.0,
    )
    result = await loop.run("slow", workspace)
    assert result.final_satisfied is False
    assert result.escalation_reason == "max_seconds_exceeded"


@pytest.mark.asyncio
async def test_budget_max_iterations_exceeded(
    workspace: Path, simple_plan: Plan, failing_evaluation: EvaluationResult,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Budget itérations dépassé → escalade après max_iterations."""
    loop = _make_loop(
        workspace=workspace,
        plan=simple_plan,
        evaluation=failing_evaluation,
        memory=FakeMemory(),
        monkeypatch=monkeypatch,
        budget=Budget(max_iterations=2, max_seconds=600, max_tokens=100_000),
    )
    result = await loop.run("never done", workspace)
    assert result.final_satisfied is False
    assert result.iterations == 2
    assert result.escalation_reason == "max_iterations_exceeded"


@pytest.mark.asyncio
async def test_budget_max_tokens_exceeded(
    workspace: Path, simple_plan: Plan, failing_evaluation: EvaluationResult,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Budget tokens dépassé → escalade."""
    loop = _make_loop(
        workspace=workspace,
        plan=simple_plan,
        evaluation=failing_evaluation,
        memory=FakeMemory(),
        monkeypatch=monkeypatch,
        budget=Budget(max_iterations=10, max_seconds=600, max_tokens=10),
        tokens_per_iteration=100,
    )
    result = await loop.run("expensive", workspace)
    assert result.final_satisfied is False
    assert result.escalation_reason == "max_tokens_exceeded"


@pytest.mark.asyncio
async def test_plan_and_evaluation_history_coherent(
    workspace: Path, simple_plan: Plan, simple_evaluation: EvaluationResult,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``plan_history`` et ``evaluation_history`` ont la même longueur."""
    loop = _make_loop(
        workspace=workspace,
        plan=simple_plan,
        evaluation=simple_evaluation,
        memory=FakeMemory(),
        monkeypatch=monkeypatch,
    )
    result = await loop.run("coherent", workspace)
    assert len(result.plan_history) == len(result.evaluation_history)


@pytest.mark.asyncio
async def test_memory_remember_skipped_on_failure(
    workspace: Path, simple_plan: Plan, failing_evaluation: EvaluationResult,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``remember`` n'est **pas** appelé si l'évaluation échoue."""
    memory = FakeMemory()
    loop = _make_loop_with_escalation(
        workspace=workspace,
        plan=simple_plan,
        evaluation=failing_evaluation,
        escalation_reason="max_revisions_exceeded",
        memory=memory,
        monkeypatch=monkeypatch,
    )
    result = await loop.run("failing", workspace)
    assert result.final_satisfied is False
    assert not memory.records


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_loop(
    *,
    workspace: Path,
    plan: Plan,
    evaluation: EvaluationResult,
    memory: Any,
    monkeypatch: pytest.MonkeyPatch,
    budget: Budget | None = None,
    elapsed_override: float | None = None,
    tokens_per_iteration: int = 0,
) -> AutonomousLoop:
    """Construit un AutonomousLoop avec un ``run_iteration`` patché."""
    orch = FakeOrchestrator()

    async def fake_run_iteration(
        _orch: Any, _ctx: Any, _iter: int, meta: dict[str, Any]
    ) -> tuple[str, Any]:
        meta["plan"] = plan
        meta["evaluation"] = evaluation
        if tokens_per_iteration:
            meta["token_usage"] = tokens_per_iteration
        return "return", ("ok", meta)

    monkeypatch.setattr(
        "forgecode.core.agent.autonomous_loop.run_iteration",
        fake_run_iteration,
    )

    if elapsed_override is not None:
        # Override time.monotonic pour simuler un temps écoulé.
        call_count = {"n": 0}

        def fake_monotonic() -> float:
            call_count["n"] += 1
            if call_count["n"] == 1:
                return 0.0
            return elapsed_override

        monkeypatch.setattr(
            "forgecode.core.agent.autonomous_loop.time.monotonic",
            fake_monotonic,
        )

    return AutonomousLoop(
        planner=MagicMock(),
        evaluator=MagicMock(),
        memory=memory,
        orchestrator=orch,
        budget=budget or Budget(),
    )


def _make_loop_with_sequence(
    *,
    workspace: Path,
    plans: list[Plan],
    evaluations: list[EvaluationResult],
    memory: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> AutonomousLoop:
    """Construit un AutonomousLoop avec une séquence de plans/évaluations."""
    orch = FakeOrchestrator()
    state = {"i": 0}

    async def fake_run_iteration(
        _orch: Any, _ctx: Any, _iter: int, meta: dict[str, Any]
    ) -> tuple[str, Any]:
        i = state["i"]
        state["i"] += 1
        meta["plan"] = plans[i]
        meta["evaluation"] = evaluations[i]
        return "return", ("ok", meta)

    monkeypatch.setattr(
        "forgecode.core.agent.autonomous_loop.run_iteration",
        fake_run_iteration,
    )

    return AutonomousLoop(
        planner=MagicMock(),
        evaluator=MagicMock(),
        memory=memory,
        orchestrator=orch,
        budget=Budget(),
    )


def _make_loop_with_escalation(
    *,
    workspace: Path,
    plan: Plan,
    evaluation: EvaluationResult,
    escalation_reason: str,
    memory: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> AutonomousLoop:
    """Construit un AutonomousLoop dont le bridge escalade."""
    orch = FakeOrchestrator()

    async def fake_run_iteration(
        _orch: Any, _ctx: Any, _iter: int, meta: dict[str, Any]
    ) -> tuple[str, Any]:
        meta["plan"] = plan
        meta["evaluation"] = evaluation
        meta["escalation"] = {
            "reason": escalation_reason,
            "detail": "test",
            "objective": "x",
        }
        return "return", ("escalated", meta)

    monkeypatch.setattr(
        "forgecode.core.agent.autonomous_loop.run_iteration",
        fake_run_iteration,
    )

    return AutonomousLoop(
        planner=MagicMock(),
        evaluator=MagicMock(),
        memory=memory,
        orchestrator=orch,
        budget=Budget(),
    )

# ---------------------------------------------------------------------------
# Bug C : reset d'état inter-itérations
# ---------------------------------------------------------------------------


class TestResetIterationState:
    """Tests pour _reset_iteration_state (bug C)."""

    def test_clears_iteration_local_keys(self) -> None:
        """Les clés par-itération sont effacées."""
        from forgecode.core.agent.autonomous_loop import (
            _reset_iteration_state,
        )

        ctx = MagicMock()
        ctx.metadata = {
            "reviewer_verdict": {"approve": False},
            "patch": "diff...",
            "test_output": "output",
            "last_error": "boom",
        }

        _reset_iteration_state(ctx)

        assert "reviewer_verdict" not in ctx.metadata
        assert "patch" not in ctx.metadata
        assert "test_output" not in ctx.metadata
        assert "last_error" not in ctx.metadata
        assert ctx.metadata == {}

    def test_preserves_persistent_keys(self) -> None:
        """Les clés persistantes (workspace_root, user_input) sont préservées."""
        from forgecode.core.agent.autonomous_loop import (
            _reset_iteration_state,
        )

        ctx = MagicMock()
        ctx.metadata = {
            "workspace_root": "/tmp/ws",
            "user_input": "create hello.py",
            "reviewer_verdict": {"approve": False},
        }

        _reset_iteration_state(ctx)

        assert ctx.metadata == {
            "workspace_root": "/tmp/ws",
            "user_input": "create hello.py",
        }

    def test_noop_on_missing_metadata(self) -> None:
        """ctx sans attribut metadata → pas de crash."""
        from forgecode.core.agent.autonomous_loop import (
            _reset_iteration_state,
        )

        ctx = MagicMock(spec=[])  # pas d'attribut metadata
        _reset_iteration_state(ctx)  # ne doit pas lever

    def test_noop_on_non_dict_metadata(self) -> None:
        """ctx.metadata non-dict → pas de crash."""
        from forgecode.core.agent.autonomous_loop import (
            _reset_iteration_state,
        )

        ctx = MagicMock()
        ctx.metadata = "not a dict"
        _reset_iteration_state(ctx)  # ne doit pas lever

    def test_noop_on_empty_metadata(self) -> None:
        """ctx.metadata vide → pas de crash."""
        from forgecode.core.agent.autonomous_loop import (
            _reset_iteration_state,
        )

        ctx = MagicMock()
        ctx.metadata = {}
        _reset_iteration_state(ctx)
        assert ctx.metadata == {}


@pytest.mark.asyncio
class TestResetBetweenIterations:
    async def test_reviewer_verdict_does_not_leak_across_iterations(
        self,
        workspace: Path,
        simple_plan: Plan,
        simple_evaluation: EvaluationResult,
        failing_evaluation: EvaluationResult,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """reviewer_verdict posé à l'itération N est effacé au début de N+1."""

        ctx = MagicMock()
        ctx.metadata = {}
        ctx.user_input = "test"

        iterations_seen: list[dict[str, Any]] = []
        state = {"i": 0}
        evaluations = [failing_evaluation, simple_evaluation]

        async def fake_run_iteration(
            _orch: Any, _ctx: Any, iteration: int, meta: dict[str, Any]
        ) -> tuple[str, Any]:
            # Snapshot AVANT que l'itération n'écrive
            iterations_seen.append(dict(ctx.metadata))
            i = state["i"]
            state["i"] += 1
            # Simule les écritures de l'itération
            ctx.metadata["reviewer_verdict"] = {
                "approve": i == 1,
                "iteration": iteration,
            }
            ctx.metadata["patch"] = f"patch_{iteration}"
            meta["plan"] = simple_plan
            meta["evaluation"] = evaluations[i]
            return "return", ("ok", meta)

        monkeypatch.setattr(
            "forgecode.core.agent.autonomous_loop.run_iteration",
            fake_run_iteration,
        )

        orch = MagicMock()
        orch.build_autonomous_context.return_value = ctx
        orch.event_bus = None   # ← pas d'event bus → emit_typed no-op

        loop = AutonomousLoop(
            planner=MagicMock(),
            evaluator=MagicMock(),
            memory=cast(ProceduralMemory, FakeMemory()),
            orchestrator=orch,
            budget=Budget(max_iterations=3),
        )

        await loop.run("test", workspace)

        # Itération 1 : metadata vide au départ
        assert iterations_seen[0] == {}
        # Itération 2 : metadata vide au départ (le reviewer_verdict
        # de l'itération 1 a été effacé par _reset_iteration_state)
        assert "reviewer_verdict" not in iterations_seen[1]
        assert "patch" not in iterations_seen[1]
