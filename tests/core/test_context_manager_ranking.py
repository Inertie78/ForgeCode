# tests/core/test_context_manager_ranking.py

"""Tests for ContextManager ranking integration (chantier 7)."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from forgecode.core.context.context_manager import (
    ContextManager,
    _fallback_chain,
)
from forgecode.core.context.ranking import (
    BM25Config,
    LexicalRanker,
    RankingConfig,
)


# -------------------------------------------------------------------
# Fixtures
# -------------------------------------------------------------------


@pytest.fixture
def workspace(tmp_path):
    """A small workspace with 2 Python files."""
    (tmp_path / "auth.py").write_text(
        "def login(user, password):\n"
        "    return user == 'admin' and password == 'secret'\n"
    )
    (tmp_path / "utils.py").write_text(
        "def add(a, b):\n"
        "    return a + b\n"
    )
    return tmp_path


@pytest.fixture
def lexical_config():
    """RankingConfig forcing lexical strategy."""
    return RankingConfig(strategy="lexical")


@pytest.fixture
def bm25_config():
    """RankingConfig forcing bm25 strategy."""
    return RankingConfig(strategy="bm25", bm25=BM25Config())


# -------------------------------------------------------------------
# Fallback chain (pure function)
# -------------------------------------------------------------------


class TestFallbackChain:
    def test_hybrid_chain(self):
        assert _fallback_chain("hybrid") == ("hybrid", "bm25", "lexical")

    def test_sbert_chain(self):
        assert _fallback_chain("sbert") == ("sbert", "bm25", "lexical")

    def test_bm25_chain(self):
        assert _fallback_chain("bm25") == ("bm25", "lexical")

    def test_lexical_chain(self):
        assert _fallback_chain("lexical") == ("lexical",)

    def test_unknown_chain_falls_back_to_lexical(self):
        assert _fallback_chain("weird") == ("lexical",)


# -------------------------------------------------------------------
# Ranker construction
# -------------------------------------------------------------------


class TestRankerConstruction:
    def test_default_uses_config_strategy(self, workspace, lexical_config):
        cm = ContextManager(str(workspace), ranking_config=lexical_config)
        assert cm.strategy == "lexical"
        assert isinstance(cm._ranker, LexicalRanker)

    def test_explicit_strategy_overrides_config(self, workspace, lexical_config):
        cm = ContextManager(
            str(workspace),
            ranking_config=lexical_config,
            strategy="bm25",
        )
        assert cm.strategy == "bm25"
        # bm25 ranker is not LexicalRanker
        assert not isinstance(cm._ranker, LexicalRanker)

    def test_bm25_ranker_used(self, workspace, bm25_config):
        cm = ContextManager(str(workspace), ranking_config=bm25_config)
        assert cm.strategy == "bm25"
        assert type(cm._ranker).__name__ == "BM25Ranker"

    def test_no_scorer_attribute_anymore(self, workspace, lexical_config):
        cm = ContextManager(str(workspace), ranking_config=lexical_config)
        # D-CTX-2: self.scorer removed
        assert not hasattr(cm, "scorer")


# -------------------------------------------------------------------
# Fallback behavior (D-CTX-9)
# -------------------------------------------------------------------


class TestFallback:
    def test_falls_back_to_lexical_when_bm25_factory_fails(
        self, workspace, caplog
    ):
        """If build_ranker('bm25') raises, the manager falls back to lexical."""
        from forgecode.core.context import context_manager as cm_module

        real_build_ranker = cm_module.build_ranker

        def fake_build_ranker(strategy, **kwargs):
            if strategy == "bm25":
                raise ImportError("simulated bm25 failure")
            return real_build_ranker(strategy, **kwargs)

        config = RankingConfig(strategy="bm25")

        with patch.object(
            cm_module, "build_ranker", side_effect=fake_build_ranker
        ):
            with caplog.at_level("WARNING"):
                cm = ContextManager(
                    str(workspace),
                    ranking_config=config,
                )

        assert isinstance(cm._ranker, LexicalRanker)
        # Warning was logged once
        warnings = [r for r in caplog.records if r.levelname == "WARNING"]
        assert len(warnings) == 1
        assert "bm25" in warnings[0].getMessage()
        assert "lexical" in warnings[0].getMessage()

    def test_falls_back_to_bm25_when_hybrid_fails(self, workspace, caplog):
        """If build_ranker('hybrid') raises, try bm25 first."""
        from forgecode.core.context import context_manager as cm_module

        real_build_ranker = cm_module.build_ranker

        def fake_build_ranker(strategy, **kwargs):
            if strategy == "hybrid":
                raise ImportError("simulated sbert failure")
            return real_build_ranker(strategy, **kwargs)

        config = RankingConfig(strategy="hybrid")

        with patch.object(
            cm_module, "build_ranker", side_effect=fake_build_ranker
        ):
            with caplog.at_level("WARNING"):
                cm = ContextManager(
                    str(workspace),
                    ranking_config=config,
                )

        assert type(cm._ranker).__name__ == "BM25Ranker"
        warnings = [r for r in caplog.records if r.levelname == "WARNING"]
        assert len(warnings) == 1
        assert "hybrid" in warnings[0].getMessage()
        assert "bm25" in warnings[0].getMessage()

    def test_no_warning_when_no_fallback(self, workspace, caplog):
        """No warning when the configured strategy builds successfully."""
        config = RankingConfig(strategy="lexical")

        with caplog.at_level("WARNING"):
            ContextManager(str(workspace), ranking_config=config)

        warnings = [r for r in caplog.records if r.levelname == "WARNING"]
        assert len(warnings) == 0

    def test_raises_if_every_strategy_fails(self, workspace):
        """If even lexical fails, we raise (programming error)."""
        from forgecode.core.context import context_manager as cm_module

        def always_fail(strategy, **kwargs):  # noqa: ARG001
            raise RuntimeError(f"fail {strategy}")

        config = RankingConfig(strategy="lexical")

        with patch.object(cm_module, "build_ranker", side_effect=always_fail):
            with pytest.raises(RuntimeError, match="No ranking strategy"):
                ContextManager(str(workspace), ranking_config=config)


# -------------------------------------------------------------------
# build_context output
# -------------------------------------------------------------------


class TestBuildContext:
    @pytest.mark.asyncio
    async def test_returns_dicts_with_is_summarized(
        self, workspace, lexical_config
    ):
        cm = ContextManager(str(workspace), ranking_config=lexical_config)
        result = await cm.build_context("auth")

        assert isinstance(result, list)
        for entry in result:
            assert "path" in entry
            assert "content" in entry
            assert "score" in entry
            assert "is_summarized" in entry
            assert isinstance(entry["is_summarized"], bool)

    @pytest.mark.asyncio
    async def test_lexical_strategy_finds_auth_file(
        self, workspace, lexical_config
    ):
        cm = ContextManager(str(workspace), ranking_config=lexical_config)
        result = await cm.build_context("auth")

        paths = [e["path"] for e in result]
        assert any("auth" in p for p in paths)

    @pytest.mark.asyncio
    async def test_explicit_matches_short_circuit_ranking(
        self, workspace, lexical_config
    ):
        """Direct matches (explicit path in query) skip the ranker."""
        cm = ContextManager(str(workspace), ranking_config=lexical_config)
        result = await cm.build_context("open auth.py please")

        # Direct-match path: score is 1.0, is_summarized is False
        assert len(result) >= 1
        auth = next(e for e in result if "auth" in e["path"])
        assert auth["score"] == 1.0
        assert auth["is_summarized"] is False


# -------------------------------------------------------------------
# Summarizer plumbing
# -------------------------------------------------------------------


class TestSummarizerPlumbing:
    def test_default_summarizer_is_created(self, workspace, lexical_config):
        cm = ContextManager(str(workspace), ranking_config=lexical_config)
        assert cm.summarizer is not None

    def test_explicit_summarizer_is_used(self, workspace, lexical_config):
        from forgecode.core.context.summarizer import (
            ContextSummarizer,
            SummarizerConfig,
        )

        custom = ContextSummarizer(config=SummarizerConfig(max_doc_chars=10))
        cm = ContextManager(
            str(workspace),
            ranking_config=lexical_config,
            summarizer=custom,
        )
        assert cm.summarizer is custom


# -------------------------------------------------------------------
# Default values (D-RANK-1)
# -------------------------------------------------------------------


def test_default_strategy_is_sbert() -> None:
    """Default strategy must be 'sbert' (D-RANK-1).

    Justification (benchmark 30 queries, 752 files):
      sbert:  hit@1=0.500, mrr=0.614, ndcg@10=0.682
      bm25:   hit@1=0.067, mrr=0.260, ndcg@10=0.345
      hybrid: hit@1=0.333, mrr=0.483, ndcg@10=0.537
    """
    cfg = RankingConfig()
    assert cfg.strategy == "sbert"
