# tests/core/test_context_summarizer.py

"""Tests for core.context.summarizer."""

from __future__ import annotations

import threading

import pytest

from forgecode.core.context.summarizer import (
    ClassSummary,
    ContextSummarizer,
    ContextSummary,
    FunctionSummary,
    SummarizerConfig,
)

# -------------------------------------------------------------------
# Fixtures / helpers
# -------------------------------------------------------------------


SAMPLE_MODULE = '''"""Module docstring."""

import os
from pathlib import Path

CONSTANT = 42


class Greeter:
    """A greeter."""

    def __init__(self, name: str) -> None:
        self.name = name

    def greet(self) -> str:
        """Say hi."""
        return f"hi {self.name}"

    def _private(self) -> None:
        pass


def compute(x: int, y: int = 0) -> int:
    """Add two numbers."""
    return x + y


async def fetch(url: str) -> bytes:
    return b""
'''


def _ok_hook(path: str, content: str) -> str:  # noqa: ARG001
    return "LLM summary text"


def _fail_hook(path: str, content: str) -> str:  # noqa: ARG001
    raise RuntimeError("boom")


# Event utilisé par _slow_hook pour être interruptible.
# Sans ça, un thread bloqué dans time.sleep() reste en vie même
# après shutdown() du pool, et finit par saturer les tests suivants.
_slow_hook_event = threading.Event()


def _slow_hook(path: str, content: str) -> str:  # noqa: ARG001
    # Attend jusqu'à 0.5s, mais peut être libéré immédiatement si
    # le test fait _slow_hook_event.set(). Évite un thread bloqué.
    _slow_hook_event.wait(timeout=0.5)
    return "too late"


# -------------------------------------------------------------------
# ContextSummary
# -------------------------------------------------------------------


class TestContextSummary:
    def test_is_frozen(self):
        summary = ContextSummary(path="a.py")
        with pytest.raises(Exception):
            summary.path = "b.py"  # type: ignore[misc]

    def test_is_hashable(self):
        summary = ContextSummary(path="a.py")
        assert hash(summary) is not None
        assert {summary} == {summary}

    def test_default_fields_empty(self):
        summary = ContextSummary(path="a.py")
        assert summary.imports == ()
        assert summary.classes == ()
        assert summary.functions == ()
        assert summary.module_doc is None
        assert summary.is_llm_generated is False
        assert summary.fallback_reason is None

    def test_to_prompt_contains_path(self):
        summary = ContextSummary(path="a.py")
        assert "a.py" in summary.to_prompt()

    def test_to_prompt_renders_classes_and_functions(self):
        summary = ContextSummary(
            path="a.py",
            classes=(
                ClassSummary(name="Foo", methods=("bar", "baz")),
            ),
            functions=(
                FunctionSummary(name="f", signature="(x: int) -> int"),
            ),
        )
        text = summary.to_prompt()
        assert "class Foo:" in text
        assert "def bar(...)" in text
        assert "def f(x: int) -> int" in text

    def test_to_prompt_marks_llm(self):
        summary = ContextSummary(path="a.py", is_llm_generated=True)
        assert "LLM" in summary.to_prompt()


# -------------------------------------------------------------------
# SummarizerConfig
# -------------------------------------------------------------------


class TestSummarizerConfig:
    def test_defaults(self):
        cfg = SummarizerConfig()
        assert cfg.timeout_s == 5.0
        assert cfg.use_llm is False
        assert cfg.max_doc_chars == 240

    def test_is_frozen(self):
        cfg = SummarizerConfig()
        with pytest.raises(Exception):
            cfg.timeout_s = 1.0  # type: ignore[misc]

    def test_rejects_non_positive_timeout(self):
        with pytest.raises(ValueError):
            SummarizerConfig(timeout_s=0.0)

    def test_rejects_non_positive_max_doc_chars(self):
        with pytest.raises(ValueError):
            SummarizerConfig(max_doc_chars=0)


# -------------------------------------------------------------------
# AST extraction
# -------------------------------------------------------------------


class TestASTExtraction:
    def setup_method(self):
        self.summarizer = ContextSummarizer()

    def test_imports_extracted(self):
        summary = self.summarizer.summarize("a.py", SAMPLE_MODULE)
        assert any("import os" in imp for imp in summary.imports)
        assert any("from pathlib import Path" in imp for imp in summary.imports)

    def test_classes_extracted(self):
        summary = self.summarizer.summarize("a.py", SAMPLE_MODULE)
        assert len(summary.classes) == 1
        assert summary.classes[0].name == "Greeter"
        # Private methods filtered out
        assert "greet" in summary.classes[0].methods
        assert "_private" not in summary.classes[0].methods

    def test_class_doc_extracted(self):
        summary = self.summarizer.summarize("a.py", SAMPLE_MODULE)
        assert summary.classes[0].doc == "A greeter."

    def test_functions_extracted(self):
        summary = self.summarizer.summarize("a.py", SAMPLE_MODULE)
        names = [f.name for f in summary.functions]
        assert "compute" in names
        assert "fetch" in names

    def test_function_signature_has_annotations(self):
        summary = self.summarizer.summarize("a.py", SAMPLE_MODULE)
        compute = next(f for f in summary.functions if f.name == "compute")
        assert "int" in compute.signature
        assert "x" in compute.signature

    def test_function_doc_extracted(self):
        summary = self.summarizer.summarize("a.py", SAMPLE_MODULE)
        compute = next(f for f in summary.functions if f.name == "compute")
        assert compute.doc == "Add two numbers."

    def test_module_doc_extracted(self):
        summary = self.summarizer.summarize("a.py", SAMPLE_MODULE)
        assert summary.module_doc == "Module docstring."

    def test_nominal_path_has_no_fallback_reason(self):
        summary = self.summarizer.summarize("a.py", SAMPLE_MODULE)
        assert summary.fallback_reason is None
        assert summary.is_llm_generated is False

    def test_empty_content_short_circuits(self):
        summary = self.summarizer.summarize("a.py", "   \n\n")
        assert summary.fallback_reason == "empty_content"
        assert summary.path == "a.py"


# -------------------------------------------------------------------
# Fallbacks
# -------------------------------------------------------------------


class TestFallbacks:
    def setup_method(self):
        self.summarizer = ContextSummarizer()

    def test_syntax_error_falls_back_to_regex(self):
        bad = "import os\nclass Foo:\n    def broken(\n"
        summary = self.summarizer.summarize("a.py", bad)
        assert summary.fallback_reason == "ast_failed"
        assert any("import os" in imp for imp in summary.imports)
        assert any(c.name == "Foo" for c in summary.classes)

    def test_non_python_content_returns_minimal_summary(self):
        binary = "\x00\x01\x02not python at all"
        summary = self.summarizer.summarize("a.bin", binary)
        assert summary.path == "a.bin"
        # No structured data extractable
        assert summary.classes == ()
        assert summary.functions == ()

    def test_never_raises_on_any_input(self):
        summarizer = ContextSummarizer()
        for content in [
            "",
            "   ",
            "\x00\x01",
            "def ",
            "class",
            "\n\n\n",
            "import",
            "if True:\n    pass",
            "async def f(): pass",
            "match x:\n    case 1: pass",
        ]:
            result = summarizer.summarize("x.py", content)
            assert isinstance(result, ContextSummary)

    def test_huge_pathological_content_does_not_crash(self):
        # 200 KB of "x x x ..." — pathological for the AST parser.
        # The summarizer must fall back to regex (or empty) without
        # raising and without consuming unbounded memory.
        pathological = "x " * 100_000
        summary = self.summarizer.summarize("big.py", pathological)
        assert summary.path == "big.py"
        assert summary.fallback_reason == "ast_failed"

    def test_content_above_ast_size_cap_skips_ast(self):
        # Content just above the cap must skip AST entirely and go
        # straight to regex, regardless of syntactic validity.
        from forgecode.core.context.summarizer.ast_extractor import (
            MAX_AST_BYTES,
        )
        # Valid Python but huge — should still be skipped by the cap.
        content = "x = 1\n" * (MAX_AST_BYTES // 6 + 100)
        summary = self.summarizer.summarize("big.py", content)
        assert summary.fallback_reason == "ast_failed"

# -------------------------------------------------------------------
# LLM hook
# -------------------------------------------------------------------


class TestLLMHook:
    def test_hook_not_called_when_use_llm_false(self):
        calls = []

        def hook(path: str, content: str) -> str:
            calls.append(path)
            return "x"

        summarizer = ContextSummarizer(
            config=SummarizerConfig(use_llm=False),
            summarizer_fn=hook,
        )
        summarizer.summarize("a.py", SAMPLE_MODULE)
        assert calls == []

    def test_hook_not_called_when_not_provided(self):
        summarizer = ContextSummarizer(
            config=SummarizerConfig(use_llm=True),
            summarizer_fn=None,
        )
        summary = summarizer.summarize("a.py", SAMPLE_MODULE)
        assert summary.is_llm_generated is False

    def test_hook_called_when_enabled(self):
        calls = []

        def hook(path: str, content: str) -> str:
            calls.append((path, content))
            return "llm output"

        summarizer = ContextSummarizer(
            config=SummarizerConfig(use_llm=True),
            summarizer_fn=hook,
        )
        summary = summarizer.summarize("a.py", SAMPLE_MODULE)
        assert calls == [("a.py", SAMPLE_MODULE)]
        assert summary.is_llm_generated is True
        assert "llm output" in summary.to_prompt()

    def test_llm_keeps_ast_metadata(self):
        summarizer = ContextSummarizer(
            config=SummarizerConfig(use_llm=True),
            summarizer_fn=lambda p, c: "llm output",
        )
        summary = summarizer.summarize("a.py", SAMPLE_MODULE)
        assert any("import os" in imp for imp in summary.imports)
        assert len(summary.classes) == 1

    def test_llm_failure_falls_back_to_ast(self):
        summarizer = ContextSummarizer(
            config=SummarizerConfig(use_llm=True),
            summarizer_fn=_fail_hook,
        )
        summary = summarizer.summarize("a.py", SAMPLE_MODULE)
        assert summary.is_llm_generated is False
        assert summary.fallback_reason is None  # AST succeeded
        assert len(summary.classes) == 1

    def test_llm_timeout_falls_back_to_ast(self):
        _slow_hook_event.clear()
        try:
            summarizer = ContextSummarizer(
                config=SummarizerConfig(use_llm=True, timeout_s=0.1),
                summarizer_fn=_slow_hook,
            )
            summary = summarizer.summarize("a.py", SAMPLE_MODULE)
            assert summary.is_llm_generated is False
            assert len(summary.classes) == 1
        finally:
            # Libère le thread du pool immédiatement (pas d'attente
            # résiduelle de 0.5s qui saturerait le pool suivant).
            _slow_hook_event.set()

    def test_llm_empty_output_falls_back(self):
        summarizer = ContextSummarizer(
            config=SummarizerConfig(use_llm=True),
            summarizer_fn=lambda p, c: "   ",
        )
        summary = summarizer.summarize("a.py", SAMPLE_MODULE)
        assert summary.is_llm_generated is False


# -------------------------------------------------------------------
# Docstring truncation
# -------------------------------------------------------------------


class TestTruncation:
    def test_long_docstring_truncated(self):
        long_doc = "x" * 1000
        module = f'"""{long_doc}"""\n'
        summarizer = ContextSummarizer(
            config=SummarizerConfig(max_doc_chars=50)
        )
        summary = summarizer.summarize("a.py", module)
        assert summary.module_doc is not None
        assert len(summary.module_doc) <= 50
        assert summary.module_doc.endswith("…")
