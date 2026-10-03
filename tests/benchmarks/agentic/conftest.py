# tests/benchmarks/agentic/conftest.py

"""
Fixtures partagées pour les tests agentiques.

Fournit SmartFakeLLM : un faux LLM qui inspecte le prompt pour
deviner quel rôle l'appelle, et retourne la réponse correspondante.

Avantages :
    - résiste aux changements de workflow (ajout d'étapes)
    - un seul objet à configurer par test
    - capture tous les prompts (pour les assertions)

Usage :
    llm = SmartFakeLLM()  # réponses par défaut (bonnes)
    llm = SmartFakeLLM(code=BAD_CODE, tests=BAD_TESTS)
"""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.models.core import CompletionRequest, CompletionResponse, LLMConfig


# ---------------------------------------------------------------------------
# RÉPONSES PAR DÉFAUT
# ---------------------------------------------------------------------------

DEFAULT_PLAN = (
    "1. Définir la fonction fibonacci.\n"
    "2. Tester avec 0, 1, 2, 3, 10."
)

DEFAULT_CODE = (
    'def fibonacci(n: int) -> int:\n'
    '    """Retourne le n-ième nombre de Fibonacci."""\n'
    "    if n < 2:\n"
    "        return n\n"
    "    a, b = 0, 1\n"
    "    for _ in range(n):\n"
    "        a, b = b, a + b\n"
    "    return a\n"
)

DEFAULT_TESTS = (
    "from solution import fibonacci\n"
    "def test_0(): assert fibonacci(0) == 0\n"
    "def test_1(): assert fibonacci(1) == 1\n"
    "def test_10(): assert fibonacci(10) == 55\n"
)

DEFAULT_REVIEW = '{"verdict": "ok", "comment": "clean"}'


# ---------------------------------------------------------------------------
# SMART FAKE LLM
# ---------------------------------------------------------------------------


class SmartFakeLLM:
    """
    Faux LLM qui devine le rôle à partir du contenu du prompt.

    Attributs configurables (modifiables après instanciation) :
        plan, code, tests, review
        debugger_code   (réponse du debugger, si différent de code)
        tester_fix_tests (réponse du tester_fix, si différent de tests)

    Compteurs :
        prompts : liste de tous les prompts reçus
        calls_by_role : dict {rôle: nombre d'appels}

    Méthodes overridables (via sous-classe) :
        on_planner, on_coder, on_tester, on_tester_fix,
        on_debugger, on_reviewer
    """

    def __init__(
        self,
        *,
        plan: str = DEFAULT_PLAN,
        code: str = DEFAULT_CODE,
        tests: str = DEFAULT_TESTS,
        review: str = DEFAULT_REVIEW,
        debugger_code: str | None = None,
        tester_fix_tests: str | None = None,
        model_name: str = "fake",
    ) -> None:
        self.plan = plan
        self.code = code
        self.tests = tests
        self.review = review
        self.debugger_code = debugger_code
        self.tester_fix_tests = tester_fix_tests

        self.prompts: list[str] = []
        self.calls_by_role: dict[str, int] = {}

        self.config = LLMConfig(model_name=model_name)

    # --- API publique ---

    async def complete(
        self, request: CompletionRequest
    ) -> CompletionResponse:
        user_content = self._extract_user_content(request)
        self.prompts.append(user_content)

        role = self._detect_role(user_content)
        self.calls_by_role[role] = self.calls_by_role.get(role, 0) + 1

        text = self._dispatch(role, user_content)
        return CompletionResponse(text=text)

    @property
    def n_calls(self) -> int:
        return len(self.prompts)

    def calls_for(self, role: str) -> int:
        """Nombre d'appels pour un rôle donné."""
        return self.calls_by_role.get(role, 0)

    # --- Détection du rôle ---

    @staticmethod
    def _extract_user_content(request: CompletionRequest) -> str:
        """Récupère le contenu user du premier message."""
        for msg in request.messages:
            if msg.get("role") == "user":
                return msg.get("content", "")
        return ""

    @staticmethod
    def _detect_role(content: str) -> str:
        """
        Détecte le rôle à partir du contenu du prompt.

        Ordre de priorité (du plus spécifique au plus général) :
            1. reviewer    → contient "JSON :"
            2. tester_fix  → contient "Tests actuels :"
            3. debugger    → contient "Erreur :" ET "Tests :"
            4. tester      → contient "Tests :" (sans "Erreur :")
            5. coder       → contient "Code :" (sans "Tests :")
            6. planner     → tout le reste (contient "Plan :")

        Notes :
            - tester a "Code :" + "Tests :" mais PAS "Erreur :"
            - debugger a "Code :" + "Tests :" + "Erreur :"
            - coder a "Plan :" + "Code :" mais PAS "Tests :"
        """
        if "JSON :" in content:
            return "reviewer"
        if "Tests actuels :" in content:
            return "tester_fix"
        if "Erreur :" in content:
            # Debugger : code + tests + erreur
            return "debugger"
        if "Tests :" in content:
            # Tester : code + tests (sans erreur)
            return "tester"
        if "Code :" in content:
            # Coder : plan + code
            return "coder"
        # Planner : task + "Plan :"
        return "planner"

    # --- Dispatch ---

    def _dispatch(self, role: str, content: str) -> str:
        """Retourne la réponse pour un rôle donné."""
        handlers = {
            "planner": self.on_planner,
            "coder": self.on_coder,
            "tester": self.on_tester,
            "tester_fix": self.on_tester_fix,
            "debugger": self.on_debugger,
            "reviewer": self.on_reviewer,
        }
        handler = handlers.get(role)
        if handler is None:
            raise RuntimeError(f"Unknown role: {role}")
        return handler(content)

    # --- Handlers (overridables dans les sous-classes) ---

    def on_planner(self, content: str) -> str:
        return self.plan

    def on_coder(self, content: str) -> str:
        return self.code

    def on_tester(self, content: str) -> str:
        return self.tests

    def on_tester_fix(self, content: str) -> str:
        if self.tester_fix_tests is not None:
            return self.tester_fix_tests
        return self.tests

    def on_debugger(self, content: str) -> str:
        if self.debugger_code is not None:
            return self.debugger_code
        return self.code

    def on_reviewer(self, content: str) -> str:
        # Si le prompt contient le statut sandbox, adapter le verdict
        # pour rester cohérent (le reviewer réel ferait pareil).
        if "PASSED" in content and "FAILED" not in content:
            return self.review  # confiance en la config par défaut
        return self.review

# ---------------------------------------------------------------------------
# FAKE ORCHESTRATOR
# ---------------------------------------------------------------------------


class FakeOrchestrator:
    """
    Faux AgentOrchestrator pour les tests.

    Simule handle_with_meta() et context_factory.create().
    Écrit un solution.py dans le workspace.
    """

    def __init__(
        self,
        *,
        code: str = "",
        workspace_root: Path | None = None,
        should_fail: bool = False,
    ) -> None:
        self.code = code or DEFAULT_CODE
        self.workspace_root = Path(workspace_root or "workspace")
        self.should_fail = should_fail
        self.calls: list[str] = []
        self.config = type("C", (), {"workspace_root": str(self.workspace_root)})()
        self.context_factory = self  # self est le context_factory

    def create(self, user_input: str, history=None):
        """Simule context_factory.create()."""
        return type("Ctx", (), {"user_input": user_input})()

    async def handle_with_meta(self, ctx):
        """Simule handle_with_meta()."""
        self.calls.append(ctx.user_input)

        if self.should_fail:
            raise RuntimeError("FakeOrchestrator: forced failure")

        # Écrire le code dans le workspace (comme le vrai orchestrateur)
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        (self.workspace_root / "solution.py").write_text(
            self.code, encoding="utf-8"
        )

        return (
            {"success": True, "output": "Done."},
            {"timeline": ["[FAKE]"], "errors_detected": 0},
        )


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def smart_llm() -> SmartFakeLLM:
    """Fixture par défaut : SmartFakeLLM avec réponses bonnes."""
    return SmartFakeLLM()

@pytest.fixture
def fake_orchestrator(tmp_path) -> FakeOrchestrator:
    """Fixture par défaut : FakeOrchestrator dans tmp_path."""
    return FakeOrchestrator(workspace_root=tmp_path / "workspace")


__all__ = [
    "SmartFakeLLM",
    "DEFAULT_PLAN",
    "DEFAULT_CODE",
    "DEFAULT_TESTS",
    "DEFAULT_REVIEW",
    "smart_llm",
]
