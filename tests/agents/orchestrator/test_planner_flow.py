# tests/agents/orchestrator/test_planner_flow.py

"""
Tests unitaires du package planner_flow.

Couvre :
    - ast_detection (build_ast_step_from_edit — le C 14 décomposé)
    - ast_enhancement (requires_ast_edit, enhance_step, enhance_plan)
    - steps_cleanup (deduplicate_file_actions, normalize_test_step)
    - plan_validation (prepare_plan, validate_steps)
"""

from __future__ import annotations

from typing import Any

import pytest

from forgecode.agents.orchestrator.planner_flow.ast_detection import (
    build_ast_step_from_edit,
    detect_operation_from_instructions,
)
from forgecode.agents.orchestrator.planner_flow.ast_enhancement import (
    enhance_plan,
    enhance_step,
    requires_ast_edit,
)
from forgecode.agents.orchestrator.planner_flow.plan_validation import (
    invalid_plan_meta,
    prepare_plan,
    validate_steps,
)
from forgecode.agents.orchestrator.planner_flow.steps_cleanup import (
    deduplicate_file_actions,
    normalize_test_step,
    normalize_test_steps,
)


# ===========================================================================
# detect_operation_from_instructions
# ===========================================================================

class TestDetectOperation:
    def test_rename_keywords(self):
        assert detect_operation_from_instructions("rename foo to bar") == "rename_symbol"
        assert detect_operation_from_instructions("renommer foo") == "rename_symbol"
        assert detect_operation_from_instructions("change the name of x") == "rename_symbol"

    def test_delete_keywords(self):
        assert detect_operation_from_instructions("delete function foo") == "delete_function"
        assert detect_operation_from_instructions("remove function foo") == "delete_function"
        assert detect_operation_from_instructions("supprimer foo") == "delete_function"

    def test_replace_body_keywords(self):
        assert detect_operation_from_instructions("replace body of foo") == "replace_body"
        assert detect_operation_from_instructions("change body") == "replace_body"
        assert detect_operation_from_instructions("modifier le corps") == "replace_body"

    def test_insert_keywords(self):
        assert detect_operation_from_instructions("insert code here") == "insert_code"
        assert detect_operation_from_instructions("add function foo") == "insert_code"
        assert detect_operation_from_instructions("ajouter une fonction") == "insert_code"

    def test_no_match(self):
        assert detect_operation_from_instructions("just a comment") is None

    def test_not_a_string(self):
        assert detect_operation_from_instructions(None) is None  # type: ignore[arg-type]
        assert detect_operation_from_instructions(42) is None  # type: ignore[arg-type]

    def test_rename_wins_over_delete(self):
        """Priorité : rename avant delete."""
        assert detect_operation_from_instructions(
            "rename and delete foo"
        ) == "rename_symbol"


# ===========================================================================
# build_ast_step_from_edit (le C 14 décomposé)
# ===========================================================================

class TestBuildAstStepFromEdit:
    def test_no_operation_returns_original_step(self):
        """Pas d'opération détectée → step inchangé."""
        step = {"path": "a.py", "instructions": "just a comment"}
        result = build_ast_step_from_edit(step)
        assert result is step

    def test_rename_with_regex_match(self):
        step = {"path": "a.py", "instructions": "rename foo to bar"}
        result = build_ast_step_from_edit(step)
        assert result["type"] == "ast_edit"
        assert result["tool"] == "ast_edit"
        assert result["operation"] == "rename_symbol"
        assert result["target"] == {"symbol": "foo", "new_name": "bar"}

    def test_rename_with_quoted_names(self):
        step = {"path": "a.py", "instructions": 'rename "foo" to "bar"'}
        result = build_ast_step_from_edit(step)
        assert result["target"] == {"symbol": "foo", "new_name": "bar"}

    def test_rename_with_function_keyword(self):
        step = {"path": "a.py", "instructions": "rename function foo to bar"}
        result = build_ast_step_from_edit(step)
        assert result["target"] == {"symbol": "foo", "new_name": "bar"}

    def test_rename_fallback_to_step_fields(self):
        """Pas de match regex → fallback sur old_name/symbol du step."""
        step = {
            "path": "a.py",
            "instructions": "rename it",
            "old_name": "old",
            "new_name": "new",
        }
        result = build_ast_step_from_edit(step)
        assert result["target"]["symbol"] == "old"
        assert result["target"]["new_name"] == "new"

    def test_rename_fallback_symbol_field(self):
        step = {
            "path": "a.py",
            "instructions": "rename it",
            "symbol": "old",
            "new_name": "new",
        }
        result = build_ast_step_from_edit(step)
        assert result["target"]["symbol"] == "old"

    def test_delete_function_with_regex_match(self):
        step = {"path": "a.py", "instructions": "delete function foo"}
        result = build_ast_step_from_edit(step)
        assert result["operation"] == "delete_function"
        assert result["target"] == {"function": "foo"}

    def test_delete_function_fallback(self):
        """Fallback sur 'function' quand la regex ne matche pas."""
        step = {
            "path": "a.py",
            "instructions": "delete",
            "function": "bar",
        }
        result = build_ast_step_from_edit(step)
        assert result["target"]["function"] == "bar"

    def test_delete_function_fallback_name(self):
        """Fallback sur 'name' quand ni regex ni 'function'."""
        step = {
            "path": "a.py",
            "instructions": "delete",
            "name": "baz",
        }
        result = build_ast_step_from_edit(step)
        assert result["target"]["function"] == "baz"

    def test_replace_body_with_new_body(self):
        step = {
            "path": "a.py",
            "instructions": "replace body foo",
            "new_body": "return 42",
        }
        result = build_ast_step_from_edit(step)
        assert result["operation"] == "replace_body"
        assert result["target"]["function"] == "foo"
        assert result["target"]["new_body"] == "return 42"

    def test_replace_body_with_body_fallback(self):
        step = {
            "path": "a.py",
            "instructions": "replace body",
            "body": "return 1",
        }
        result = build_ast_step_from_edit(step)
        assert result["target"]["new_body"] == "return 1"

    def test_preserves_path_language_code(self):
        step = {
            "path": "src/x.py",
            "language": "rust",
            "instructions": "rename a to b",
            "code": "some code",
        }
        result = build_ast_step_from_edit(step)
        assert result["path"] == "src/x.py"
        assert result["language"] == "rust"
        assert result["code"] == "some code"

    def test_default_language_is_python(self):
        step = {"path": "a.py", "instructions": "rename a to b"}
        result = build_ast_step_from_edit(step)
        assert result["language"] == "python"

    def test_instruction_field_fallback(self):
        """Utilise 'instruction' si 'instructions' absent."""
        step = {"path": "a.py", "instruction": "rename a to b"}
        result = build_ast_step_from_edit(step)
        assert result["operation"] == "rename_symbol"


# ===========================================================================
# requires_ast_edit
# ===========================================================================

class TestRequiresAstEdit:
    def test_rename(self):
        assert requires_ast_edit({"instructions": "rename foo"}) is True

    def test_delete_function(self):
        assert requires_ast_edit({"instructions": "delete function x"}) is True

    def test_insert_code(self):
        assert requires_ast_edit({"instructions": "insert code"}) is True

    def test_refactor(self):
        assert requires_ast_edit({"instructions": "refactor this"}) is True

    def test_no_match(self):
        assert requires_ast_edit({"instructions": "just a comment"}) is False

    def test_instruction_field(self):
        assert requires_ast_edit({"instruction": "rename foo"}) is True

    def test_empty_step(self):
        assert requires_ast_edit({}) is False


# ===========================================================================
# enhance_step / enhance_plan
# ===========================================================================

class TestEnhanceStep:
    def test_already_ast_edit_untouched(self):
        step = {"type": "ast_edit", "path": "a.py"}
        assert enhance_step(step) is step

    def test_edit_with_rename_becomes_ast_edit(self):
        step = {"type": "edit", "path": "a.py", "instructions": "rename a to b"}
        result = enhance_step(step)
        assert result["type"] == "ast_edit"
        assert result["operation"] == "rename_symbol"

    def test_edit_without_ast_operation_untouched(self):
        step = {"type": "edit", "path": "a.py", "instructions": "just edit"}
        assert enhance_step(step) is step

    def test_non_dict_untouched(self):
        assert enhance_step("not a dict") == "not a dict"  # type: ignore[arg-type]


class TestEnhancePlan:
    def test_not_a_dict(self):
        assert enhance_plan("not a dict") is None  # type: ignore[arg-type]

    def test_no_steps_key(self):
        """Plan sans clé 'steps' → steps vide considéré valide."""
        result = enhance_plan({})
        assert result == {"steps": []}

    def test_steps_not_a_list(self):
        assert enhance_plan({"steps": "not a list"}) is None

    def test_steps_contains_non_dict(self):
        assert enhance_plan({"steps": [1, 2, 3]}) is None

    def test_valid_plan(self):
        plan = {"steps": [{"path": "a.py"}]}
        prepared, error = prepare_plan(plan)
        assert error is None
        assert prepared is not None          # ← narrow pour Pylance
        assert len(prepared["steps"]) == 1


# ===========================================================================
# deduplicate_file_actions — NOUVEAU CONTRAT (post-correctif 1)
# ===========================================================================

class TestDeduplicateFileActions:
    """
    Tests du nouveau contrat de dédup sémantique.

    Règles :
    - read_file : dédupliqué par (tool, path)
    - write_file / edit_file / generate_patch / etc. : JAMAIS dédupliqués
    - steps sans path (review, finish) : préservés
    """

    # ------------------------------------------------------------------
    # Cas limites (récupérés de l'ancienne version)
    # ------------------------------------------------------------------

    def test_empty_list(self):
        """Liste vide → liste vide."""
        assert deduplicate_file_actions([]) == []

    def test_steps_without_path_kept(self):
        """Steps sans 'path' (review, finish) → préservés tels quels."""
        steps = [
            {"type": "review"},
            {"type": "finish"},
        ]
        assert deduplicate_file_actions(steps) == steps

    # ------------------------------------------------------------------
    # Nouveau contrat : read_file dédupliqué
    # ------------------------------------------------------------------

    def test_read_duplicate_removed(self):
        """Deux read_file sur le même path → 1 seul."""
        steps = [
            {"path": "a.py", "tool": "read_file"},
            {"path": "a.py", "tool": "read_file"},
        ]
        result = deduplicate_file_actions(steps)
        assert len(result) == 1

    def test_mixed_read_and_write(self):
        """read_file dédupliqué, write_file préservé."""
        steps = [
            {"path": "a.py", "tool": "read_file"},
            {"path": "a.py", "tool": "read_file"},
            {"path": "a.py", "tool": "write_file"},
        ]
        result = deduplicate_file_actions(steps)
        assert len(result) == 2  # 1 read + 1 write
        assert [s["tool"] for s in result] == ["read_file", "write_file"]

    def test_different_paths_not_deduplicated(self):
        """Paths différents → rien dédupliqué (même tool)."""
        steps = [
            {"path": "a.py", "tool": "read_file"},
            {"path": "b.py", "tool": "read_file"},
        ]
        result = deduplicate_file_actions(steps)
        assert len(result) == 2

    # ------------------------------------------------------------------
    # Nouveau contrat : tools séquentiels JAMAIS dédupliqués
    # ------------------------------------------------------------------

    def test_sequential_tools_never_deduplicated(self):
        """write_file / edit_file sur le même path → préservés."""
        steps = [
            {"path": "a.py", "tool": "write_file"},
            {"path": "a.py", "tool": "write_file"},
        ]
        result = deduplicate_file_actions(steps)
        assert len(result) == 2

    def test_generate_patch_sequential_preserved(self):
        """Le cas réel du correctif 1 : 3 generate_patch préservés."""
        steps = [
            {"path": "arch.dot", "tool": "generate_patch_from_instructions"},
            {"path": "arch.dot", "tool": "generate_patch_from_instructions"},
            {"path": "arch.dot", "tool": "generate_patch_from_instructions"},
        ]
        result = deduplicate_file_actions(steps)
        assert len(result) == 3

    # ------------------------------------------------------------------
    # Ordre préservé
    # ------------------------------------------------------------------

    def test_preserves_order(self):
        """Ordre préservé malgré la dédup des read."""
        steps = [
            {"path": "a.py", "tool": "read_file"},
            {"path": "b.py", "tool": "read_file"},
            {"path": "a.py", "tool": "read_file"},   # doublon → retiré
            {"path": "b.py", "tool": "write_file"},
        ]
        result = deduplicate_file_actions(steps)
        # 1 a.py read + 1 b.py read + 1 b.py write = 3
        assert [s["tool"] for s in result] == [
            "read_file", "read_file", "write_file",
        ]
        # Vérifie aussi que l'ordre des paths est bien préservé
        assert [s["path"] for s in result] == ["a.py", "b.py", "b.py"]


# ===========================================================================
# normalize_test_step
# ===========================================================================

class TestNormalizeTestStep:
    def test_non_dict_untouched(self):
        assert normalize_test_step("not a dict") == "not a dict"  # type: ignore[arg-type]

    def test_non_run_command_untouched(self):
        step = {"tool": "edit_file"}
        assert normalize_test_step(step) is step

    def test_run_command_without_command(self):
        step = {"tool": "run_command"}
        assert normalize_test_step(step) is step

    def test_run_command_with_pytest(self):
        step = {"tool": "run_command", "command": "pytest tests/"}
        result = normalize_test_step(step)
        assert result["tool"] == "run_tests"
        assert result["type"] == "execute"

    def test_run_command_with_test_keyword(self):
        step = {"tool": "run_command", "command": "python -m unittest"}
        result = normalize_test_step(step)
        assert result["tool"] == "run_tests"

    def test_run_command_non_test_untouched(self):
        step = {"tool": "run_command", "command": "ls -la"}
        assert normalize_test_step(step) is step

    def test_preserves_path_timeout_max_output(self):
        step = {
            "tool": "run_command",
            "command": "pytest",
            "path": "src",
            "timeout": 120,
            "max_output": 4000,
        }
        result = normalize_test_step(step)
        assert result["path"] == "src"
        assert result["timeout"] == 120
        assert result["max_output"] == 4000


class TestNormalizeTestSteps:
    def test_applies_to_all(self):
        steps = [
            {"tool": "run_command", "command": "pytest"},
            {"tool": "edit_file"},
        ]
        result = normalize_test_steps(steps)
        assert result[0]["tool"] == "run_tests"
        assert result[1]["tool"] == "edit_file"


# ===========================================================================
# validate_steps / prepare_plan
# ===========================================================================

class TestValidateSteps:
    def test_valid(self):
        assert validate_steps({"steps": [{"a": 1}, {"b": 2}]}) is True

    def test_empty_steps(self):
        assert validate_steps({"steps": []}) is True

    def test_no_steps_key(self):
        """Plan sans clé 'steps' → steps vide considéré valide."""
        result = enhance_plan({})
        assert result == {"steps": []}

    def test_steps_not_a_list(self):
        assert validate_steps({"steps": "not a list"}) is False

    def test_steps_contains_non_dict(self):
        assert validate_steps({"steps": [1, 2]}) is False


class TestInvalidPlanMeta:
    def test_structure(self):
        meta = invalid_plan_meta("boom")
        assert meta["timeline"] == ["boom"]
        assert meta["patches"] == []
        assert meta["reviews"] == []
        assert meta["patch_diff"] == ""
        assert meta["tools_used"] == []
        assert meta["last_tool"] is None


class TestPreparePlan:
    def test_valid_plan(self):
        plan = {"steps": [{"path": "a.py"}]}
        prepared, error = prepare_plan(plan)
        assert error is None
        assert prepared is not None
        assert len(prepared["steps"]) == 1

    def test_invalid_plan_returns_error(self):
        plan = {"steps": "not a list"}
        prepared, error = prepare_plan(plan)
        assert prepared is None
        assert error is not None
        assert "mal formé" in error["timeline"][0]

    def test_deduplication_applied(self):
        """
        Deux read_file sur le même path → 1 après prepare_plan.

        NOTE : le step doit avoir 'tool': 'read_file' pour être dédupliqué
        (nouveau contrat sémantique post-correctif 1).
        """
        plan = {
            "steps": [
                {"path": "a.py", "tool": "read_file"},
                {"path": "a.py", "tool": "read_file"},
            ]
        }
        prepared, error = prepare_plan(plan)
        assert error is None
        assert prepared is not None
        assert len(prepared["steps"]) == 1

    def test_enhancement_applied(self):
        plan = {
            "steps": [
                {"type": "edit", "path": "a.py", "instructions": "rename a to b"},
            ]
        }
        prepared, error = prepare_plan(plan)
        assert error is None
        assert prepared is not None
        assert prepared["steps"][0]["type"] == "ast_edit"
