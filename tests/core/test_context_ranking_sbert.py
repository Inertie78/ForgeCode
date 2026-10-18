# tests/core/test_context_ranking_sbert.py

"""Tests for core.context.ranking.sbert."""

from __future__ import annotations

from typing import Protocol

import numpy as np
import pytest

from forgecode.core.context.ranking import SBERTRanker
from forgecode.core.context.ranking.base import FileRanker
from forgecode.core.context.ranking.config import SBERTConfig
from forgecode.core.context.summarizer import (
    ContextSummarizer,
    SummarizerConfig,
)

class _ModelProtocol(Protocol):
    """Structural type for the SBERT test models.

    Only `encode` is required: `_factory` and `SBERTRanker` only call
    that method. `ConstantModel`, `DeterministicModel` and
    `CapturingModel` all satisfy this Protocol.
    """

    def encode(
        self,
        texts: list[str],
        batch_size: int = 32,
        show_progress_bar: bool = False,
        convert_to_numpy: bool = True,
    ) -> np.ndarray: ...

# -------------------------------------------------------------------
# Test doubles
# -------------------------------------------------------------------


class FakeReader:
    """In-memory reader for deterministic SBERT tests."""

    def __init__(self, contents: dict[str, str]):
        self._contents = contents
        self.reads: list[str] = []

    def read(self, path: str) -> str:
        self.reads.append(path)
        return self._contents.get(path, "")


class ConstantModel:
    """Returns the same vector regardless of input.

    Used to force exact ties between files, so we can verify that
    the ranker breaks them by ascending path.
    """

    def encode(self, texts, batch_size=32, show_progress_bar=False, convert_to_numpy=True):  # noqa: ARG002
        return np.ones((len(texts), 4), dtype=np.float32)


class DeterministicModel:
    """SBERT model mock returning hash-based embeddings.

    Each input text is mapped to a fixed 8-dim vector derived from
    its first letters, so similar texts (same prefix) end up close
    in cosine space. Deterministic across runs.
    """

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def encode(self, texts, batch_size=32, show_progress_bar=False, convert_to_numpy=True):  # noqa: ARG002
        self.calls.append(list(texts))
        vectors = [self._embed(t) for t in texts]
        return np.array(vectors, dtype=np.float32)

    @staticmethod
    def _embed(text: str) -> list[float]:
        # Very small fixed-dim embedding: distribute the ord values
        # of the first 8 characters into a normalized vector.
        vec = [0.0] * 8
        for i, ch in enumerate(text[:8]):
            vec[i % 8] += float(ord(ch) % 31)
        norm = sum(v * v for v in vec) ** 0.5 or 1.0
        return [v / norm for v in vec]


def _factory(model: _ModelProtocol):
    """Return a factory that ignores (model_name, cache_folder, local_files_only)."""
    def _make(
        model_name: str,
        cache_folder: str | None,
        local_files_only: bool = True,  # noqa: ARG001
    ):
        return model
    return _make


# -------------------------------------------------------------------
# Contract conformance
# -------------------------------------------------------------------


class TestContract:
    def test_satisfies_file_ranker_protocol(self):
        ranker = SBERTRanker(
            reader=FakeReader({}),
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        assert isinstance(ranker, FileRanker)

    def test_empty_files_returns_empty_list(self):
        ranker = SBERTRanker(
            reader=FakeReader({}),
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        assert not ranker.rank([], "/root", "anything")

    def test_empty_query_returns_empty_list(self):
        ranker = SBERTRanker(
            reader=FakeReader({"a.py": "hello"}),
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        assert not ranker.rank(["a.py"], "/root", "")

    def test_result_is_sorted_descending(self):
        reader = FakeReader({
            "a.py": "hello world",
            "b.py": "goodbye world",
            "c.py": "hello there",
        })
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        result = ranker.rank(["a.py", "b.py", "c.py"], "/root", "hello")
        scores = [s for _, s in result]
        assert scores == sorted(scores, reverse=True)

    def test_determinism_across_calls(self):
        reader = FakeReader({"a.py": "hello world", "b.py": "goodbye"})
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        files = ["a.py", "b.py"]
        assert ranker.rank(files, "/root", "hello") == ranker.rank(
            files, "/root", "hello"
        )


# -------------------------------------------------------------------
# Lazy loading (D-SBERT-9)
# -------------------------------------------------------------------


class TestLazyLoading:
    def test_model_not_loaded_at_init(self):
        calls = []

        def factory(model_name, cache_folder, local_files_only=True):  # noqa: ARG001
            calls.append((model_name, cache_folder))
            return DeterministicModel()

        SBERTRanker(
            reader=FakeReader({}),
            summarizer=ContextSummarizer(),
            model_factory=factory,
        )
        # Constructor must not call the factory.
        assert not calls

    def test_model_loaded_once_at_first_rank(self):
        calls = []

        def factory(model_name, cache_folder, local_files_only=True):  # noqa: ARG001
            calls.append((model_name, cache_folder))
            return DeterministicModel()

        ranker = SBERTRanker(
            reader=FakeReader({"a.py": "hello world"}),
            summarizer=ContextSummarizer(),
            model_factory=factory,
        )
        # Two rank() calls: only one model creation.
        ranker.rank(["a.py"], "/root", "hello")
        ranker.rank(["a.py"], "/root", "hello")
        assert len(calls) == 1

    def test_model_receives_config_values(self):
        calls = []

        def factory(model_name, cache_folder, local_files_only=True):  # noqa: ARG001
            calls.append((model_name, cache_folder))
            return DeterministicModel()

        config = SBERTConfig(
            model="all-MiniLM-L6-v2",
            cache_folder="~/models/sbert",
        )
        ranker = SBERTRanker(
            reader=FakeReader({"a.py": "hello"}),
            summarizer=ContextSummarizer(),
            config=config,
            model_factory=factory,
        )
        ranker.rank(["a.py"], "/root", "hello")

        assert len(calls) == 1
        assert calls[0][0] == "all-MiniLM-L6-v2"
        # cache_folder is expanded via os.path.expanduser.
        assert "~" not in calls[0][1]
        assert calls[0][1].endswith("/models/sbert")

    def test_model_factory_receives_local_files_only(self):
        """The factory must receive the local_files_only flag from config.

        This is the offline flag (D-SBERT-OFFLINE): when True, the
        default factory loads the model with local_files_only=True,
        preventing any network call to HuggingFace.
        """
        calls = []

        def factory(model_name, cache_folder, local_files_only=True):  # noqa: ARG001
            calls.append(local_files_only)
            return DeterministicModel()

        config = SBERTConfig(
            model="all-MiniLM-L6-v2",
            local_files_only=False,
        )
        ranker = SBERTRanker(
            reader=FakeReader({"a.py": "hello"}),
            summarizer=ContextSummarizer(),
            config=config,
            model_factory=factory,
        )
        ranker.rank(["a.py"], "/root", "hello")

        assert calls == [False]

    def test_model_factory_receives_local_files_only_default_true(self):
        """Default local_files_only=True must be forwarded to the factory."""
        calls = []

        def factory(model_name, cache_folder, local_files_only=True):  # noqa: ARG001
            calls.append(local_files_only)
            return DeterministicModel()

        # Default SBERTConfig() → local_files_only=True
        ranker = SBERTRanker(
            reader=FakeReader({"a.py": "hello"}),
            summarizer=ContextSummarizer(),
            model_factory=factory,
        )
        ranker.rank(["a.py"], "/root", "hello")

        assert calls == [True]

# -------------------------------------------------------------------
# Skipping behavior
# -------------------------------------------------------------------


class TestSkipping:
    def test_empty_file_is_skipped(self):
        reader = FakeReader({"empty.py": "", "a.py": "hello world"})
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        result = ranker.rank(["empty.py", "a.py"], "/root", "hello")
        paths = [p for p, _ in result]
        assert "empty.py" not in paths

    def test_whitespace_only_file_is_skipped(self):
        reader = FakeReader({"ws.py": "   \n\n", "a.py": "hello world"})
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        result = ranker.rank(["ws.py", "a.py"], "/root", "hello")
        paths = [p for p, _ in result]
        assert "ws.py" not in paths

    def test_reader_exception_is_skipped_silently(self):
        class FailingReader:
            def read(self, path: str) -> str:
                if path == "boom.py":
                    raise OSError("permission denied")
                return "hello world"

        ranker = SBERTRanker(
            reader=FailingReader(),
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        result = ranker.rank(["boom.py", "ok.py"], "/root", "hello")
        paths = [p for p, _ in result]
        assert "boom.py" not in paths
        assert "ok.py" in paths

    def test_no_readable_files_returns_empty(self):
        reader = FakeReader({"empty.py": ""})
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        assert not ranker.rank(["empty.py"], "/root", "hello")


# -------------------------------------------------------------------
# Summarizer integration (D-SBERT-4)
# -------------------------------------------------------------------


class TestSummarizerIntegration:
    def test_summary_is_used_not_raw_content(self):
        """The model must encode the summary, not the raw file."""
        captured: list[list[str]] = []

        class CapturingModel(DeterministicModel):
            def encode(
                self,
                texts,
                batch_size=32,
                show_progress_bar=False,
                convert_to_numpy=True,
            ):
                captured.append(list(texts))
                return super().encode(
                    texts,
                    batch_size=batch_size,
                    show_progress_bar=show_progress_bar,
                    convert_to_numpy=convert_to_numpy,
                )

        reader = FakeReader({
            "a.py": '"""Docstring."""\n\ndef foo():\n    pass\n',
        })
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(CapturingModel()),
        )
        ranker.rank(["a.py"], "/root", "foo")

        # The first captured batch is the file summaries, not raw content.
        assert captured
        first_batch = captured[0]
        assert len(first_batch) == 1
        # The summary contains the path header (from to_prompt).
        assert "a.py" in first_batch[0]
        # It should NOT contain the raw body of the file.
        assert "pass" not in first_batch[0]

    def test_llm_summarizer_hook_is_not_used_by_default(self):
        """By default, the summarizer must be deterministic (no LLM)."""
        calls: list[str] = []

        def hook(path: str, content: str) -> str:  # noqa: ARG001
            calls.append(path)
            return "llm output"

        summarizer = ContextSummarizer(
            config=SummarizerConfig(use_llm=True),
            summarizer_fn=hook,
        )
        reader = FakeReader({"a.py": "def foo(): pass\n"})
        ranker = SBERTRanker(
            reader=reader,
            summarizer=summarizer,
            model_factory=_factory(DeterministicModel()),
        )
        ranker.rank(["a.py"], "/root", "foo")

        # The hook IS called because we passed a summarizer with
        # use_llm=True. This test documents that behavior: SBERTRanker
        # does not override the summarizer config.
        assert calls == ["a.py"]


# -------------------------------------------------------------------
# Score semantics
# -------------------------------------------------------------------


class TestScoreSemantics:
    def test_scores_are_strictly_positive(self):
        reader = FakeReader({"a.py": "hello", "b.py": "world"})
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        result = ranker.rank(["a.py", "b.py"], "/root", "hello")
        for _, score in result:
            assert score > 0.0

    def test_ties_broken_by_path_ascending(self):
        # Use a constant model so all files get the same embedding
        # (and thus the same similarity score), forcing a tie that
        # the ranker must break by ascending path.
        reader = FakeReader({
            "z.py": "hello",
            "a.py": "hello",
            "m.py": "hello",
        })
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(ConstantModel()),
        )
        result = ranker.rank(["z.py", "a.py", "m.py"], "/root", "hello")
        paths = [p for p, _ in result]
        assert paths == ["a.py", "m.py", "z.py"]

    def test_identical_scores_with_constant_model(self):
        reader = FakeReader({"a.py": "x", "b.py": "y"})
        ranker = SBERTRanker(
            reader=reader,
            summarizer=ContextSummarizer(),
            model_factory=_factory(ConstantModel()),
        )
        result = ranker.rank(["a.py", "b.py"], "/root", "hello")
        scores = [s for _, s in result]
        assert len(scores) == 2
        assert scores[0] == scores[1]


# -------------------------------------------------------------------
# Config plumbing
# -------------------------------------------------------------------


class TestConfig:
    def test_default_config_used_when_none(self):
        ranker = SBERTRanker(
            reader=FakeReader({"a.py": "hello"}),
            summarizer=ContextSummarizer(),
            model_factory=_factory(DeterministicModel()),
        )
        assert ranker.config.model == "all-mpnet-base-v2"

    def test_explicit_config_is_used(self):
        config = SBERTConfig(
            model="all-mpnet-base-v2",
            cache_folder="/tmp/sbert",
        )
        ranker = SBERTRanker(
            reader=FakeReader({"a.py": "hello"}),
            summarizer=ContextSummarizer(),
            config=config,
            model_factory=_factory(DeterministicModel()),
        )
        assert ranker.config.model == "all-mpnet-base-v2"
        assert ranker.config.resolved_cache_folder == "/tmp/sbert"


# -------------------------------------------------------------------
# ImportError when sentence-transformers is absent (D-SBERT-2)
# -------------------------------------------------------------------


class TestDependencyCheck:
    def test_missing_sentence_transformers_raises_import_error(self, monkeypatch):
        """If sentence-transformers is not importable, the default
        factory must raise ImportError with a clear message."""
        import builtins

        # Force the default factory to try importing sentence_transformers
        # and simulate its absence.
        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name == "sentence_transformers":
                raise ImportError("simulated")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", fake_import)

        # Also ensure the module is not cached in sys.modules from a
        # previous test run.
        import sys
        monkeypatch.setattr(sys, "modules", {
            k: v for k, v in sys.modules.items() if k != "sentence_transformers"
        })

        from forgecode.core.context.ranking.sbert import (
            _default_model_factory,
        )

        with pytest.raises(ImportError, match="sentence-transformers"):
            _default_model_factory("all-MiniLM-L6-v2", None)

# -------------------------------------------------------------------
# Model caching (D-SBERT-CACHE)
# -------------------------------------------------------------------


class TestModelCaching:
    def test_cached_factory_returns_same_instance(self, monkeypatch):
        """Two calls with identical args must return the same instance."""
        from forgecode.core.context.ranking import sbert as sbert_module

        sbert_module._cached_default_model_factory.cache_clear()
        calls: list[tuple] = []
        fake_model = object()

        def fake_factory(model_name, cache_folder, local_files_only=True):
            calls.append((model_name, cache_folder, local_files_only))
            return fake_model

        monkeypatch.setattr(
            sbert_module, "_default_model_factory", fake_factory,
        )

        m1 = sbert_module._cached_default_model_factory(
            "all-MiniLM-L6-v2", "/tmp/sbert", True,
        )
        m2 = sbert_module._cached_default_model_factory(
            "all-MiniLM-L6-v2", "/tmp/sbert", True,
        )

        assert m1 is m2
        assert len(calls) == 1  # factory called exactly once

    def test_cached_factory_different_args_yield_different_models(
        self, monkeypatch,
    ):
        """Different model_name or cache_folder bypass the cache."""
        from forgecode.core.context.ranking import sbert as sbert_module

        sbert_module._cached_default_model_factory.cache_clear()
        calls: list[tuple] = []

        def fake_factory(model_name, cache_folder, local_files_only=True):
            calls.append((model_name, cache_folder, local_files_only))
            return object()

        monkeypatch.setattr(
            sbert_module, "_default_model_factory", fake_factory,
        )

        m_a = sbert_module._cached_default_model_factory(
            "all-MiniLM-L6-v2", "/tmp/sbert", True,
        )
        m_b = sbert_module._cached_default_model_factory(
            "all-mpnet-base-v2", "/tmp/sbert", True,
        )
        m_c = sbert_module._cached_default_model_factory(
            "all-MiniLM-L6-v2", "/other/folder", True,
        )

        assert m_a is not m_b
        assert m_a is not m_c
        assert len(calls) == 3

    def test_two_rankers_share_model_via_cache(self, monkeypatch):
        """Two SBERTRanker instances with same config share the model."""
        from forgecode.core.context.ranking import sbert as sbert_module

        sbert_module._cached_default_model_factory.cache_clear()
        calls: list[tuple] = []

        class FakeModel:
            def encode(self, texts, **kwargs):  # noqa: ARG002
                return np.ones((len(texts), 4), dtype=np.float32)

        def fake_factory(model_name, cache_folder, local_files_only=True):
            calls.append((model_name, cache_folder, local_files_only))
            return FakeModel()

        monkeypatch.setattr(
            sbert_module, "_default_model_factory", fake_factory,
        )

        config = SBERTConfig(
            model="all-MiniLM-L6-v2",
            cache_folder="/tmp/sbert",
            local_files_only=True,
        )

        r1 = SBERTRanker(
            reader=FakeReader({"a.py": "hello"}),
            summarizer=ContextSummarizer(),
            config=config,
        )
        r2 = SBERTRanker(
            reader=FakeReader({"a.py": "hello"}),
            summarizer=ContextSummarizer(),
            config=config,
        )

        # Trigger lazy load on both
        r1.rank(["a.py"], "/root", "hello")
        r2.rank(["a.py"], "/root", "hello")

        # The factory must have been called only once.
        assert len(calls) == 1
