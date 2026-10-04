# tests/tools/patch/generate_patch_from_instructions/test_model_selector.py

from typing import Any

from forgecode.tools.patch.generate_patch_from_instructions.model_selector import (
    get_best_model_from_context,
    get_model_name,
)


# ---------------------------------------------------------
# Fakes
# ---------------------------------------------------------

class FakeModel:
    def __init__(
        self,
        role: str = "",
        name: str = "fake",
        model_name: str | None = None,
    ):
        self.role = role
        self.name = name
        if model_name is not None:
            self.model_name = model_name


class FakeModelManager:
    """Model manager avec get_by_role + models dict."""

    def __init__(self, models: dict[str, Any] | None = None, current: str | None = None):
        self.models = models or {}
        self._current = current

    def get_by_role(self, role: str):
        for model in self.models.values():
            if getattr(model, "role", None) == role:
                return model
        return None

    def get_current(self):
        return self._current

    def get(self, name: str):
        return self.models.get(name)


class FakeContext:
    def __init__(self, model_manager=None):
        self.model_manager = model_manager


# ---------------------------------------------------------
# Tests get_best_model_from_context
# ---------------------------------------------------------

class TestContextNone:
    def test_none_context(self):
        assert get_best_model_from_context(None) is None

    def test_no_model_manager(self):
        ctx = FakeContext(model_manager=None)
        assert get_best_model_from_context(ctx) is None


class TestPreferredRole:
    def test_coding_role_found(self):
        coding = FakeModel(role="coding", name="coder")
        other = FakeModel(role="general", name="other")
        mm = FakeModelManager(models={"coder": coding, "other": other})
        ctx = FakeContext(model_manager=mm)

        result = get_best_model_from_context(ctx)
        assert result is coding

    def test_coding_role_takes_priority(self):
        coding = FakeModel(role="coding", name="coder")
        architect = FakeModel(role="architect", name="arch")
        mm = FakeModelManager(models={"coder": coding, "arch": architect})
        ctx = FakeContext(model_manager=mm)

        result = get_best_model_from_context(ctx)
        assert result is coding


class TestFallbackRoles:
    def test_architect_fallback(self):
        architect = FakeModel(role="architect", name="arch")
        mm = FakeModelManager(models={"arch": architect})
        ctx = FakeContext(model_manager=mm)

        result = get_best_model_from_context(ctx)
        assert result is architect

    def test_reasoning_fallback(self):
        reasoning = FakeModel(role="reasoning", name="reas")
        mm = FakeModelManager(models={"reas": reasoning})
        ctx = FakeContext(model_manager=mm)

        result = get_best_model_from_context(ctx)
        assert result is reasoning

    def test_general_fallback(self):
        general = FakeModel(role="general", name="gen")
        mm = FakeModelManager(models={"gen": general})
        ctx = FakeContext(model_manager=mm)

        result = get_best_model_from_context(ctx)
        assert result is general

    def test_priority_order_architect_first(self):
        architect = FakeModel(role="architect", name="arch")
        reasoning = FakeModel(role="reasoning", name="reas")
        mm = FakeModelManager(models={"arch": architect, "reas": reasoning})
        ctx = FakeContext(model_manager=mm)

        result = get_best_model_from_context(ctx)
        assert result is architect


class TestCurrentModelFallback:
    def test_current_model_used_as_last_resort(self):
        current = FakeModel(role="custom", name="cur")
        mm = FakeModelManager(models={"cur": current}, current="cur")
        ctx = FakeContext(model_manager=mm)

        result = get_best_model_from_context(ctx)
        assert result is current


class TestNoModel:
    def test_empty_model_manager(self):
        mm = FakeModelManager(models={})
        ctx = FakeContext(model_manager=mm)
        assert get_best_model_from_context(ctx) is None

    def test_get_current_raises(self):
        class BrokenMM:
            def get_by_role(self, role):
                return None
            def get_current(self):
                raise RuntimeError("boom")
            def get(self, name):
                return None

        ctx = FakeContext(model_manager=BrokenMM())
        assert get_best_model_from_context(ctx) is None


class TestGetByRoleExceptions:
    def test_get_by_role_raises_falls_back(self):
        class BrokenMM:
            models = {}
            def get_by_role(self, role):
                raise RuntimeError("boom")
            def get_current(self):
                return None
            def get(self, name):
                return None

        ctx = FakeContext(model_manager=BrokenMM())
        assert get_best_model_from_context(ctx) is None


# ---------------------------------------------------------
# Tests get_model_name
# ---------------------------------------------------------

class TestGetModelName:
    def test_model_name_attribute(self):
        model = FakeModel(name="x", model_name="my-model")
        assert get_model_name(model) == "my-model"

    def test_name_attribute(self):
        model = FakeModel(name="my-name")
        assert get_model_name(model) == "my-name"

    def test_str_fallback(self):
        class Plain:
            def __str__(self):
                return "plain repr"
        assert get_model_name(Plain()) == "plain repr"

    def test_str_truncated_to_50(self):
        class LongRepr:
            def __str__(self):
                return "x" * 200
        result = get_model_name(LongRepr())
        assert len(result) == 50

    def test_exception_returns_unknown(self):
        class Broken:
            @property
            def model_name(self):
                raise RuntimeError("boom")
        assert get_model_name(Broken()) == "unknown"
