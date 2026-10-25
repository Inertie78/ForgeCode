# tests/agents/orchestrator/planner_flow/test_steps_cleanup.py

"""Tests du nettoyage et de la correction des steps."""

from __future__ import annotations

import pytest

from forgecode.agents.orchestrator.planner_flow.steps_cleanup import (
    clean_wrong_extract_steps,
    fix_wrong_extract_step,
    has_extraction_intent,
    is_wrong_extract_step,
)


# ============================================================================
# DÉTECTION
# ============================================================================

class TestIsWrongAutoRefactorStep:
    def test_detects_empty_instructions(self):
        from forgecode.agents.orchestrator.planner_flow.steps_cleanup import (
            is_wrong_auto_refactor_step,
        )
        step = {
            "tool": "generate_patch_from_instructions",
            "path": "models.py",
            "instructions": "No instructions provided",
        }
        assert is_wrong_auto_refactor_step(step) is True

    def test_detects_refactor_keyword(self):
        from forgecode.agents.orchestrator.planner_flow.steps_cleanup import (
            is_wrong_auto_refactor_step,
        )
        step = {
            "tool": "generate_patch_from_instructions",
            "path": "models.py",
            "instructions": "Refactor this file to reduce complexity",
        }
        assert is_wrong_auto_refactor_step(step) is True

    def test_ignores_valid_patch_step(self):
        from forgecode.agents.orchestrator.planner_flow.steps_cleanup import (
            is_wrong_auto_refactor_step,
        )
        step = {
            "tool": "generate_patch_from_instructions",
            "path": "auth.py",
            "instructions": "Replace session auth with JWT",
        }
        assert is_wrong_auto_refactor_step(step) is False

    def test_ignores_null_path(self):
        from forgecode.agents.orchestrator.planner_flow.steps_cleanup import (
            is_wrong_auto_refactor_step,
        )
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "No instructions provided",
        }
        assert is_wrong_auto_refactor_step(step) is False


class TestIsWrongExtractStep:
    def test_detects_generate_patch_with_null_path(self):
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "Extract the User class",
        }
        assert is_wrong_extract_step(step) is True

    def test_ignores_generate_patch_with_path(self):
        step = {
            "tool": "generate_patch_from_instructions",
            "path": "foo.py",
            "instructions": "Add a method",
        }
        assert is_wrong_extract_step(step) is False

    def test_ignores_other_tools(self):
        step = {"tool": "write_file", "path": None}
        assert is_wrong_extract_step(step) is False

    def test_ignores_non_dict(self):
        assert is_wrong_extract_step("not a dict") is False  # type: ignore[arg-type]


class TestHasExtractionIntent:
    @pytest.mark.parametrize("text", [
        "Extract the User class",
        "extrait les fonctions",
        "Move to models.py",
        "Split into 3 files",
        "Refactor the monolith",
    ])
    def test_positive(self, text):
        assert has_extraction_intent(text) is True

    @pytest.mark.parametrize("text", [
        "Add a method",
        "Rename function",
        "Fix the bug",
        "",
        None,
    ])
    def test_negative(self, text):
        assert has_extraction_intent(text) is False


# ============================================================================
# CORRECTION D'UN STEP
# ============================================================================


class TestFixWrongExtractStep:
    def test_fix_with_explicit_source_and_target(self):
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "Extract from monolith.py to models.py",
        }
        fixed = fix_wrong_extract_step(step, [step], "extract")
        assert fixed is not None
        assert fixed["tool"] == "extract_to_file"
        assert fixed["source"] == "monolith.py"
        assert fixed["target"] == "models.py"
        assert "path" not in fixed

    def test_fix_with_source_from_user_input(self):
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "The User class",
        }
        user_input = "Split monolith.py into models.py and utils.py"
        fixed = fix_wrong_extract_step(step, [step], user_input)
        assert fixed is not None
        assert fixed["source"] == "monolith.py"
        assert fixed["target"] == "models.py"

    def test_fix_second_extraction(self):
        """Deuxième extraction → target suivant."""
        already_done = {
            "tool": "extract_to_file",
            "source": "monolith.py",
            "target": "models.py",
        }
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "The utility functions",
        }
        user_input = "Split monolith.py into models.py, utils.py, main.py"
        fixed = fix_wrong_extract_step(
            step, [already_done, step], user_input,
        )
        assert fixed is not None
        assert fixed["source"] == "monolith.py"
        assert fixed["target"] == "utils.py"

    def test_no_source_returns_none(self):
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "Extract the User class",
        }
        fixed = fix_wrong_extract_step(step, [step], "")
        assert fixed is None


# ============================================================================
# PLAN COMPLET
# ============================================================================


class TestCleanWrongExtractSteps:
    def test_cleans_malformed_plan(self):
        plan = {
            "steps": [
                {"type": "list", "tool": "list_files", "path": "."},
                {
                    "type": "edit",
                    "tool": "generate_patch_from_instructions",
                    "path": None,
                    "instructions": "Extract the User class from monolith.py",
                },
                {"type": "finish"},
            ],
        }
        user_input = "Split monolith.py into models.py"
        cleaned = clean_wrong_extract_steps(plan, user_input=user_input)
        steps = cleaned["steps"]
        assert len(steps) == 3
        assert steps[1]["tool"] == "extract_to_file"
        assert steps[1]["source"] == "monolith.py"
        assert steps[1]["target"] == "models.py"

    def test_skips_unfixable_step(self):
        """Si on ne peut pas deviner, on skip."""
        plan = {
            "steps": [
                {
                    "type": "edit",
                    "tool": "generate_patch_from_instructions",
                    "path": None,
                    "instructions": "Extract something",
                },
            ],
        }
        cleaned = clean_wrong_extract_steps(plan, user_input="")
        assert len(cleaned["steps"]) == 0

    def test_does_not_convert_generate_patch_on_existing_file(self):
        """generate_patch sur fichier existant reste inchangé.

        Depuis 2026-10, la conversion generate_patch → write_file a été
        DÉSACTIVÉE dans steps_cleanup : elle créait des fichiers vides
        (new_content=""). Le vrai fix est dans le prompt du planner
        (user_prompt_builder.py) qui force write_file avec contenu complet.

        steps_cleanup ne doit donc PLUS toucher à un generate_patch sur
        fichier existant : il laisse le step inchangé, et le tool
        generate_patch tentera ses 3 retries (avec is_fragment comme
        filet). En pratique, le prompt corrigé empêche ce cas d'arriver.
        """
        plan = {
            "steps": [{
                "type": "edit",
                "tool": "generate_patch_from_instructions",
                "path": "foo.py",
                "instructions": "Add a method",
            }],
        }
        cleaned = clean_wrong_extract_steps(plan, user_input="")
        step = cleaned["steps"][0]
        assert step["tool"] == "generate_patch_from_instructions"
        assert step["path"] == "foo.py"
        assert step["instructions"] == "Add a method"


    def test_detects_generate_patch_on_existing_file(self):
        """is_generate_patch_on_existing_file détecte le cas (pour usage futur).

        La fonction de détection reste publique et testée, même si la
        conversion est désactivée. Elle pourra être réutilisée si un jour
        on veut faire un fix conditionnel (par ex. seulement si le LLM
        supporte le full-file de façon fiable).
        """
        from forgecode.agents.orchestrator.planner_flow.steps_cleanup.extract_fix import (
            is_generate_patch_on_existing_file,
        )

        assert is_generate_patch_on_existing_file({
            "tool": "generate_patch_from_instructions",
            "path": "foo.py",
        })
        assert not is_generate_patch_on_existing_file({
            "tool": "generate_patch_from_instructions",
            "path": None,
        })
        assert not is_generate_patch_on_existing_file({
            "tool": "write_file",
            "path": "foo.py",
        })
        assert not is_generate_patch_on_existing_file({
            "tool": "generate_patch_from_instructions",
        })

    def test_does_not_touch_valid_write_file_step(self):
        """write_file sur fichier existant reste inchangé."""
        plan = {
            "steps": [{
                "type": "edit",
                "tool": "write_file",
                "path": "foo.py",
                "new_content": "def foo():\n    pass\n",
            }],
        }
        cleaned = clean_wrong_extract_steps(plan, user_input="")
        assert cleaned["steps"][0] == plan["steps"][0]
        assert cleaned["steps"][0]["tool"] == "write_file"

    def test_handles_non_dict_plan(self):
        assert not clean_wrong_extract_steps({}, user_input="")
        result = clean_wrong_extract_steps(
            {"steps": "not a list"}, user_input=""
        )
        assert result["steps"] == "not a list"

# ============================================================================
# #32-bis — DISTINCTION CASCADE vs EXTRACTION MULTIPLE
# ============================================================================


class TestCascadeVsMultipleExtraction:
    """
    Vérifie que StepsCleanup distingue :
        - cascade : A → B, B → C (target_A == source_B)
        - multiple : A → B, A → C (même source)
    """

    def test_multiple_extraction_keeps_original_source(self):
        """Cas refactor_complex_class : 3 extractions depuis shapes.py."""
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "Extract the Shape abstract base class",
        }
        user_input = (
            "Refactor a monolithic shapes.py into 3 specialized modules: "
            "base.py, shapes_impl.py, factory.py"
        )
        fixed = fix_wrong_extract_step(step, [step], user_input)
        assert fixed is not None
        assert fixed["source"] == "shapes.py"
        assert fixed["target"] == "base.py"

    def test_multiple_extraction_second_step_same_source(self):
        """2e extraction multiple : source reste shapes.py."""
        already_done = {
            "tool": "extract_to_file",
            "source": "shapes.py",
            "target": "base.py",
        }
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "Extract Circle, Rectangle, Triangle",
        }
        user_input = (
            "Refactor a monolithic shapes.py into 3 specialized modules: "
            "base.py, shapes_impl.py, factory.py"
        )
        fixed = fix_wrong_extract_step(
            step, [already_done, step], user_input,
        )
        assert fixed is not None
        # La source doit rester shapes.py, PAS base.py
        assert fixed["source"] == "shapes.py"
        assert fixed["target"] == "shapes_impl.py"

    def test_cascade_uses_previous_target_as_source(self):
        """Cas cascade : la source du 2e = target du 1er."""
        already_done = {
            "tool": "extract_to_file",
            "source": "monolith.py",
            "target": "models.py",
        }
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "Extract from models.py to utils.py",
        }
        user_input = "Extract from monolith.py to models.py"
        fixed = fix_wrong_extract_step(
            step, [already_done, step], user_input,
        )
        assert fixed is not None
        # Source explicite "from models.py" → pattern prioritaire
        assert fixed["source"] == "models.py"
        assert fixed["target"] == "utils.py"

    def test_fallback_without_targets_in_text(self):
        """Pas de cibles inférables → comportement actuel préservé."""
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "Extract the User class",
        }
        user_input = "Split monolith.py into models.py"
        fixed = fix_wrong_extract_step(step, [step], user_input)
        assert fixed is not None
        assert fixed["source"] == "monolith.py"
        assert fixed["target"] == "models.py"

    def test_user_input_with_enumeration_and_separator(self):
        """
        Cas avec énumération "into X.py and Y.py".

        Vérifie que le séparateur "and" est bien géré
        (pas seulement la virgule).
        """
        step = {
            "tool": "generate_patch_from_instructions",
            "path": None,
            "instructions": "Extract the base class",
        }
        user_input = (
            "Refactor shapes.py into base.py and shapes_impl.py"
        )
        fixed = fix_wrong_extract_step(step, [step], user_input)
        assert fixed is not None
        # Source = shapes.py, cibles = base.py / shapes_impl.py
        assert fixed["source"] == "shapes.py"
        assert fixed["target"] == "base.py"
