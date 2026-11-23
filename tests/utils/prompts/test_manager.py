# tests/utils/prompts/test_manager.py

"""Unit tests for :class:`PromptManager`."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.utils.prompts.loader import PromptLoader
from forgecode.utils.prompts.manager import PromptManager, _validator_root_from
from forgecode.utils.templates.engine import TemplateEngine


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------


@pytest.fixture()
def prompt_dir(tmp_path: Path) -> Path:
    """A temporary autonomous/ directory with one prompt file."""
    d = tmp_path / "prompts" / "autonomous"
    d.mkdir(parents=True)
    (d / "greeting.md").write_text("Hello {{NAME}}!", encoding="utf-8")
    return d


@pytest.fixture()
def engine_with(tmp_path: Path) -> TemplateEngine:
    """A TemplateEngine rooted on tmp_path."""
    return TemplateEngine(base_paths=[str(tmp_path)])


# ----------------------------------------------------------------------
# load()
# ----------------------------------------------------------------------


def test_load_existing_prompt(prompt_dir: Path) -> None:
    manager = PromptManager(base_path=str(prompt_dir))
    assert manager.load("greeting.md") == "Hello {{NAME}}!"


def test_load_missing_required_raises(prompt_dir: Path) -> None:
    manager = PromptManager(base_path=str(prompt_dir))
    with pytest.raises(FileNotFoundError):
        manager.load("absent.md", required=True)


def test_load_missing_not_required_returns_empty(prompt_dir: Path) -> None:
    manager = PromptManager(base_path=str(prompt_dir))
    assert manager.load("absent.md", required=False) == ""


# ----------------------------------------------------------------------
# render()
# ----------------------------------------------------------------------


def test_render_injects_vars(tmp_path: Path, engine_with: TemplateEngine) -> None:
    (tmp_path / "t.md").write_text("Hi {{NAME}}", encoding="utf-8")
    manager = PromptManager(template_engine=engine_with)
    assert manager.render("t", NAME="Bob") == "Hi Bob"


# ----------------------------------------------------------------------
# agent()
# ----------------------------------------------------------------------


def test_agent_delegates_to_engine(tmp_path: Path, engine_with: TemplateEngine) -> None:
    agent_dir = tmp_path / "agents" / "planner"
    agent_dir.mkdir(parents=True)
    (agent_dir / "step.md").write_text("STEP {{ID}}", encoding="utf-8")

    manager = PromptManager(template_engine=engine_with)
    assert manager.agent("planner", "step", ID=7) == "STEP 7"


# ----------------------------------------------------------------------
# validate_all()
# ----------------------------------------------------------------------


def test_validate_all_returns_dict(tmp_path: Path) -> None:
    prompts_root = tmp_path / "prompts"
    prompts_root.mkdir()
    (prompts_root / "ok.md").write_text("[BLOCK]\nHi {{VAR}}", encoding="utf-8")

    manager = PromptManager(base_path=str(prompts_root))
    result = manager.validate_all()

    assert isinstance(result, dict)
    assert "ok.md" in result
    assert result["ok.md"]["ok"] is True


# ----------------------------------------------------------------------
# clear_cache()
# ----------------------------------------------------------------------


def test_clear_cache(prompt_dir: Path) -> None:
    loader = PromptLoader(base_path=str(prompt_dir))
    manager = PromptManager(base_path=str(prompt_dir), loader=loader)

    manager.load("greeting.md")
    assert loader._cache  # cache is populated

    manager.clear_cache()
    assert loader._cache == {}

    # Reload still works after clear
    assert manager.load("greeting.md") == "Hello {{NAME}}!"


# ----------------------------------------------------------------------
# Parity with PromptLoader
# ----------------------------------------------------------------------


def test_behaviour_matches_prompt_loader() -> None:
    """Loading via PromptManager must match PromptLoader exactly."""
    name = "planner_agent.md"
    loader = PromptLoader()
    manager = PromptManager()

    assert manager.load(name) == loader.load(name)


# ----------------------------------------------------------------------
# Helper: _validator_root_from()
# ----------------------------------------------------------------------


@pytest.mark.parametrize("sub", ["autonomous", "global", "react", "agents"])
def test_validator_root_from_known_subdir(tmp_path: Path, sub: str) -> None:
    base = tmp_path / "prompts" / sub
    assert _validator_root_from(str(base)) == str(tmp_path / "prompts")


def test_validator_root_from_other(tmp_path: Path) -> None:
    base = tmp_path / "elsewhere"
    assert _validator_root_from(str(base)) == str(base)

# ----------------------------------------------------------------------
# Non-régression : render() doit honorer base_path
# ----------------------------------------------------------------------


def test_render_honors_base_path(tmp_path: Path) -> None:
    """``render()`` trouve un template dans le ``base_path`` du manager.

    Avant le fix, ``TemplateEngine`` par défaut utilisait des
    chemins cwd-relatifs et ignorait complètement ``base_path``.
    """
    custom = tmp_path / "custom_prompts"
    custom.mkdir()
    (custom / "greeting.md").write_text(
        "Hello {{NAME}}!", encoding="utf-8"
    )

    manager = PromptManager(base_path=str(custom))
    assert manager.render("greeting", NAME="World") == "Hello World!"


def test_render_base_path_takes_precedence(
    tmp_path: Path, prompt_dir: Path
) -> None:
    """Un template dans ``base_path`` prime sur un template du même
    nom dans les chemins par défaut."""
    custom = tmp_path / "custom_prompts"
    custom.mkdir()
    (custom / "greeting.md").write_text(
        "CUSTOM {{NAME}}", encoding="utf-8"
    )

    manager = PromptManager(base_path=str(custom))
    # prompt_dir contient aussi un greeting.md, mais il n'est PAS
    # dans le base_path du manager → il ne doit pas gagner.
    assert manager.render("greeting", NAME="X") == "CUSTOM X"


def test_engine_instances_do_not_share_cache(
    tmp_path: Path,
) -> None:
    """Deux ``TemplateEngine`` avec des ``base_paths`` différents
    ne partagent pas leur cache (bug latent de ``lru_cache``)."""
    a_dir = tmp_path / "a"
    b_dir = tmp_path / "b"
    a_dir.mkdir()
    b_dir.mkdir()
    (a_dir / "common.md").write_text("A-content", encoding="utf-8")
    (b_dir / "common.md").write_text("B-content", encoding="utf-8")

    engine_a = TemplateEngine(base_paths=[str(a_dir)])
    engine_b = TemplateEngine(base_paths=[str(b_dir)])

    assert engine_a.render("common") == "A-content"
    assert engine_b.render("common") == "B-content"
    # L'ordre d'appel ne doit pas polluer le cache de l'autre.
    assert engine_a.render("common") == "A-content"
