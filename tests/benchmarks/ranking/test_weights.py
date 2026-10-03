# tests/benchmarks/ranking/test_weights.py

"""Tests de benchmarks.ranking.weights."""

from __future__ import annotations

import pytest

from forgecode.benchmarks.ranking.weights import (
    DEFAULT_PROFILE,
    INVERTED_METRICS,
    PROFILES,
    is_inverted,
    list_profiles,
    load_weights,
)


class TestProfiles:
    def test_all_profiles_sum_to_one(self):
        for name, profile in PROFILES.items():
            total = sum(profile.values())
            assert abs(total - 1.0) < 1e-9, (
                f"Profile '{name}' sums to {total}, not 1.0"
            )

    def test_all_profiles_have_positive_weights(self):
        for name, profile in PROFILES.items():
            for metric, weight in profile.items():
                assert weight >= 0, (
                    f"Profile '{name}' has negative weight for '{metric}'"
                )

    def test_expected_profiles_exist(self):
        assert "quality" in PROFILES
        assert "speed" in PROFILES
        assert "economy" in PROFILES
        assert "balanced" in PROFILES


class TestLoadWeights:
    def test_default_profile(self):
        w = load_weights()
        assert w == PROFILES[DEFAULT_PROFILE]

    def test_specific_profile(self):
        w = load_weights("speed")
        assert w == PROFILES["speed"]

    def test_returns_copy(self):
        w1 = load_weights("quality")
        w1["score_agentic"] = 999.0
        w2 = load_weights("quality")
        assert w2["score_agentic"] != 999.0

    def test_unknown_profile_raises(self):
        with pytest.raises(ValueError, match="Unknown profile"):
            load_weights("nonexistent")


class TestInvertedMetrics:
    def test_latency_inverted(self):
        assert is_inverted("latency_s")

    def test_turns_inverted(self):
        assert is_inverted("turns_mean")

    def test_tokens_inverted(self):
        assert is_inverted("tokens_total")

    def test_score_not_inverted(self):
        assert not is_inverted("score_agentic")
        assert not is_inverted("score_simple")
        assert not is_inverted("success_rate")

    def test_inverted_metrics_frozenset(self):
        assert isinstance(INVERTED_METRICS, frozenset)


class TestListProfiles:
    def test_returns_sorted_list(self):
        profiles = list_profiles()
        assert profiles == sorted(profiles)

    def test_contains_expected(self):
        profiles = list_profiles()
        for expected in ("quality", "speed", "economy", "balanced"):
            assert expected in profiles
