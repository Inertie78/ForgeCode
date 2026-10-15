# tests/agents/test_autonomous_output_builder.py

from forgecode.agents.autonomous.output_builder import OutputBuilder


def test_output_builder():
    b = OutputBuilder()
    out = b.build("text", ["a", "b"], "diff", ["t1"], "tool")
    assert "text" in out
    assert "Timeline" in out
    assert "diff" in out
