# tests/agents/specialized/planner/validators/test_apply_patch.py

"""
Tests unitaires pour le validateur `apply_patch`.

Vérifie que :
    - un step `apply_patch` avec un vrai diff est préservé tel quel
    - un step `apply_patch` SANS diff retombe sur
      `generate_patch_from_instructions`
"""

from __future__ import annotations

from forgecode.agents.specialized.planner.validators.edit.write_tools import (
    validate_apply_patch,
)


# ---------------------------------------------------------------------------
# CAS 1 : diff fourni → préservé
# ---------------------------------------------------------------------------

def test_validate_apply_patch_preserves_diff():
    """Un patch explicite doit être préservé tel quel."""
    diff = (
        "--- hello.py\n"
        "+++ hello.py\n"
        "@@ -1,2 +1,2 @@\n"
        " def greet(name):\n"
        "-    return \"Hello \" + name\n"
        "+    return f\"Hello, {name}!\"\n"
    )
    step = {
        "type": "edit",
        "tool": "apply_patch",
        "path": "hello.py",
        "patch": diff,
    }

    result = validate_apply_patch(step, "hello.py")

    assert result["type"] == "edit"
    assert result["tool"] == "apply_patch"
    assert result["path"] == "hello.py"
    assert result["patch"] == diff


def test_validate_apply_patch_accepts_diff_field():
    """Le champ 'diff' doit être accepté comme alias de 'patch'."""
    diff = "--- a\n+++ b\n@@ -1 +1 @@\n-x\n+y\n"
    step = {
        "type": "edit",
        "tool": "apply_patch",
        "path": "hello.py",
        "diff": diff,
    }

    result = validate_apply_patch(step, "hello.py")

    assert result["tool"] == "apply_patch"
    assert result["patch"] == diff


def test_validate_apply_patch_accepts_content_field():
    """Le champ 'content' doit être accepté comme alias de 'patch'."""
    diff = "--- a\n+++ b\n@@ -1 +1 @@\n-x\n+y\n"
    step = {
        "type": "edit",
        "tool": "apply_patch",
        "path": "hello.py",
        "content": diff,
    }

    result = validate_apply_patch(step, "hello.py")

    assert result["tool"] == "apply_patch"
    assert result["patch"] == diff


# ---------------------------------------------------------------------------
# CAS 2 : pas de diff → fallback
# ---------------------------------------------------------------------------

def test_validate_apply_patch_without_diff_falls_back():
    """Sans diff, on doit retomber sur generate_patch_from_instructions."""
    step = {
        "type": "edit",
        "tool": "apply_patch",
        "path": "hello.py",
        "instructions": "add a line",
    }

    result = validate_apply_patch(step, "hello.py")

    assert result["type"] == "edit"
    assert result["tool"] == "generate_patch_from_instructions"
    assert result["path"] == "hello.py"
    assert result["instructions"] == "add a line"


def test_validate_apply_patch_without_diff_and_instructions_uses_default():
    """Sans diff ni instructions, on utilise la valeur par défaut."""
    from forgecode.agents.specialized.planner.constants import DEFAULT_INSTRUCTIONS

    step = {
        "type": "edit",
        "tool": "apply_patch",
        "path": "hello.py",
    }

    result = validate_apply_patch(step, "hello.py")

    assert result["tool"] == "generate_patch_from_instructions"
    assert result["instructions"] == DEFAULT_INSTRUCTIONS


def test_validate_apply_patch_empty_patch_falls_back():
    """Un patch vide ('') doit aussi déclencher le fallback."""
    step = {
        "type": "edit",
        "tool": "apply_patch",
        "path": "hello.py",
        "patch": "",
        "instructions": "do something",
    }

    result = validate_apply_patch(step, "hello.py")

    assert result["tool"] == "generate_patch_from_instructions"
