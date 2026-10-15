# tests/agents/test_agent_factory.py

from forgecode.agents.orchestrator.agent_factory import AgentFactory


class FakeModelManager:
    def get_by_role(self, role):
        return None  # un dummy LLM pour les tests

    def get(self, name):
        return None  # certains agents appellent get()

    def get_current(self):
        return None  # fallback utilisé par ModelRouter



def test_agent_factory_creates_all():
    factory = AgentFactory(
        llm=None,
        tools={},
        memory=None,
        context_manager=None,
        min_score=80,
        model_manager=FakeModelManager(),
    )

    agents = {
        "planner": factory.create_planner(),
        "coding": factory.create_coding(),
        "debugger": factory.create_debugger(),
        "reviewer": factory.create_reviewer(),
        "reviewer_strict": factory.create_reviewer_strict(),
        "architect": factory.create_architect(),
    }

    for key, agent in agents.items():
        assert agent is not None
