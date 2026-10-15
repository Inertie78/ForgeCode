# tests/agents/test_react_templates.py

from forgecode.agents.react.templates import ReactTemplateEngine

def test_react_template_engine_block():
    engine = ReactTemplateEngine()

    # Le bloc REACT_SYSTEM_PROMPT doit exister dans react_loop.md
    content = engine.tpl("REACT_SYSTEM_PROMPT")
    assert "ReAct" in content or "Thought" in content

def test_react_template_engine_file():
    engine = ReactTemplateEngine()

    # Le fichier REACT_STEP_START.md doit exister
    content = engine.tpl("REACT_STEP_START", AGENT="X", STEP=1)
    assert "Step" in content
    assert "X" in content

def test_react_agent_template():
    engine = ReactTemplateEngine()

    # Le fichier prompts/react/agents/coding/system.md doit exister
    content = engine.agent_tpl("coding", "system")
    assert "CodingAgent" in content
