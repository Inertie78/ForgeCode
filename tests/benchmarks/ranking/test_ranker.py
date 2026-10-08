# tests/benchmarks/ranking/test_ranker.py

"""Tests de benchmarks.ranking.ranker."""

from __future__ import annotations

import pytest

from forgecode.benchmarks.ranking.ranker import (
    PROFILE_LABELS,
    RankedCell,
    RankedModel,
    Recommendation,
    rank,
    recommend,
)
from forgecode.benchmarks.ranking.weights import load_weights


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------


def _cell(spec_id: str, **kwargs) -> RankedCell:
    return RankedCell(spec_id=spec_id, **kwargs)


# ---------------------------------------------------------------------------
# CAS NOMINAUX
# ---------------------------------------------------------------------------


class TestRankBasic:
    def test_empty(self):
        assert rank([]) == []

    def test_single_cell(self):
        cells = [_cell("a", score_agentic=1.0)]
        result = rank(cells)
        assert len(result) == 1
        assert result[0].rank == 1
        assert result[0].spec_id == "a"
        # Un seul modèle → tous à 0.5 pour chaque métrique
        assert result[0].composite == pytest.approx(0.5, abs=1e-6)

    def test_two_cells_ordered(self):
        cells = [
            _cell("bad", score_agentic=0.3, success_rate=0.3),
            _cell("good", score_agentic=0.9, success_rate=0.9),
        ]
        result = rank(cells)
        assert result[0].spec_id == "good"
        assert result[0].rank == 1
        assert result[1].spec_id == "bad"
        assert result[1].rank == 2

    def test_three_cells(self):
        cells = [
            _cell("a", score_agentic=0.5),
            _cell("b", score_agentic=1.0),
            _cell("c", score_agentic=0.0),
        ]
        result = rank(cells)
        assert [r.spec_id for r in result] == ["b", "a", "c"]


# ---------------------------------------------------------------------------
# COMPOSITE
# ---------------------------------------------------------------------------


class TestComposite:
    def test_composite_in_range(self):
        cells = [
            _cell("a", score_agentic=0.0),
            _cell("b", score_agentic=1.0),
        ]
        result = rank(cells)
        for r in result:
            assert 0.0 <= r.composite <= 1.0

    def test_contributions_sum_to_composite(self):
        cells = [
            _cell("a", score_agentic=0.8, success_rate=0.7),
            _cell("b", score_agentic=0.4, success_rate=0.5),
        ]
        result = rank(cells)
        for r in result:
            total = sum(r.contributions.values())
            assert abs(total - r.composite) < 1e-9

    def test_contributions_keys_match_profile(self):
        weights = load_weights("quality")
        cells = [_cell("a"), _cell("b")]
        result = rank(cells)
        for r in result:
            assert set(r.contributions.keys()) == set(weights.keys())


# ---------------------------------------------------------------------------
# PROFILS
# ---------------------------------------------------------------------------


class TestProfiles:
    def test_unknown_profile_raises(self):
        with pytest.raises(ValueError, match="Unknown profile"):
            rank([_cell("a")], profile="nonexistent")

    def test_speed_vs_quality_different_ranking(self):
        # Un modèle rapide mais peu qualitatif
        fast = _cell(
            "fast",
            score_agentic=0.4,
            latency_s=0.1,
            tok_per_s=100.0,
        )
        # Un modèle lent mais très qualitatif
        smart = _cell(
            "smart",
            score_agentic=1.0,
            latency_s=10.0,
            tok_per_s=10.0,
        )

        by_quality = rank([fast, smart], profile="quality")
        by_speed = rank([fast, smart], profile="speed")

        assert by_quality[0].spec_id == "smart"
        assert by_speed[0].spec_id == "fast"


# ---------------------------------------------------------------------------
# NORMALISATION
# ---------------------------------------------------------------------------


class TestNormalizationInRanking:
    def test_inverted_latency_better_lower(self):
        low_latency = _cell("low", latency_s=0.1, score_agentic=0.5)
        high_latency = _cell("high", latency_s=10.0, score_agentic=0.5)

        result = rank([low_latency, high_latency], profile="speed")
        # Le rapide doit être devant
        assert result[0].spec_id == "low"

    def test_all_equal_metrics_neutral(self):
        cells = [
            _cell("a", score_agentic=0.5),
            _cell("b", score_agentic=0.5),
        ]
        result = rank(cells)
        assert result[0].composite == result[1].composite

    def test_none_values_default_to_zero(self):
        zero = _cell("zero")
        high = _cell("high", score_agentic=1.0, success_rate=1.0)
        result = rank([zero, high])
        assert result[0].spec_id == "high"


# ---------------------------------------------------------------------------
# RANGS
# ---------------------------------------------------------------------------


class TestRanks:
    def test_ranks_are_1_indexed(self):
        cells = [_cell("a"), _cell("b"), _cell("c")]
        result = rank(cells)
        assert [r.rank for r in result] == [1, 2, 3]

    def test_ties_keep_stable_order(self):
        cells = [
            _cell("a", score_agentic=0.5),
            _cell("b", score_agentic=0.5),
        ]
        result = rank(cells)
        assert result[0].spec_id == "a"
        assert result[1].spec_id == "b"


# ---------------------------------------------------------------------------
# SÉRIALISATION
# ---------------------------------------------------------------------------


class TestSerialization:
    def test_ranked_model_to_dict(self):
        cells = [_cell("a", score_agentic=0.8)]
        result = rank(cells)
        d = result[0].to_dict()
        assert set(d.keys()) == {
            "rank", "spec_id", "canonical_id", "composite",
            "contributions", "raw",
        }
        assert d["rank"] == 1
        assert d["spec_id"] == "a"

    def test_ranked_cell_to_dict(self):
        cell = _cell("x", score_agentic=0.5, latency_s=1.2)
        d = cell.to_dict()
        assert d["spec_id"] == "x"
        assert d["score_agentic"] == 0.5
        assert d["latency_s"] == 1.2


# ---------------------------------------------------------------------------
# recommend()
# ---------------------------------------------------------------------------


class TestRecommend:
    def test_empty(self):
        assert recommend([]) == []

    def test_one_per_profile(self):
        cells = [
            _cell("a", score_agentic=0.9),
            _cell("b", score_agentic=0.5),
        ]
        recs = recommend(cells)
        assert len(recs) == 4
        profiles = {r.profile for r in recs}
        assert profiles == {"quality", "speed", "economy", "balanced"}

    def test_custom_profiles(self):
        cells = [_cell("a", score_agentic=0.9)]
        recs = recommend(cells, profiles=["quality"])
        assert len(recs) == 1
        assert recs[0].profile == "quality"

    def test_label_from_profile_labels(self):
        cells = [_cell("a", score_agentic=0.9)]
        recs = recommend(cells, profiles=["quality"])
        assert recs[0].label == PROFILE_LABELS["quality"]

    def test_top_is_best_by_profile(self):
        fast = _cell(
            "fast", latency_s=0.1, tok_per_s=100.0, score_agentic=0.4
        )
        smart = _cell(
            "smart", score_agentic=1.0, latency_s=10.0, tok_per_s=10.0
        )
        cells = [fast, smart]

        recs = recommend(cells, profiles=["quality", "speed"])
        by_profile = {r.profile: r.spec_id for r in recs}
        assert by_profile["quality"] == "smart"
        assert by_profile["speed"] == "fast"

    def test_to_dict_shape(self):
        cells = [_cell("a", score_agentic=0.9)]
        rec = recommend(cells, profiles=["quality"])[0]
        d = rec.to_dict()
        assert set(d.keys()) == {
            "profile", "label", "spec_id", "canonical_id", "composite",
        }
        assert d["profile"] == "quality"
        assert d["spec_id"] == "a"


# ---------------------------------------------------------------------------
# INTÉGRATION
# ---------------------------------------------------------------------------


class TestIntegration:
    def test_realistic_scenario(self):
        cells = [
            _cell(
                "ollama-llama3.1-8b",
                score_simple=0.9,
                score_agentic=0.8,
                success_rate=0.85,
                latency_s=1.3,
                tok_per_s=47.0,
                turns_mean=3.2,
                tokens_total=1500,
            ),
            _cell(
                "llamacpp-llama3.1-8b-gpu",
                score_simple=0.9,
                score_agentic=0.85,
                success_rate=0.90,
                latency_s=1.1,
                tok_per_s=60.0,
                turns_mean=3.0,
                tokens_total=1400,
            ),
            _cell(
                "llamacpp-llama3.1-8b-cpu",
                score_simple=0.8,
                score_agentic=0.6,
                success_rate=0.65,
                latency_s=8.0,
                tok_per_s=8.0,
                turns_mean=4.5,
                tokens_total=2000,
            ),
        ]

        result = rank(cells, profile="quality")
        assert len(result) == 3
        # Le GPU llama.cpp doit battre CPU
        ids = [r.spec_id for r in result]
        assert ids.index("llamacpp-llama3.1-8b-gpu") < ids.index(
            "llamacpp-llama3.1-8b-cpu"
        )
