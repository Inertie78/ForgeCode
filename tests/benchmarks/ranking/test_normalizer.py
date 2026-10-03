# tests/benchmarks/ranking/test_normalizer.py

"""Tests de benchmarks.ranking.normalizer."""

from __future__ import annotations

from forgecode.benchmarks.ranking.normalizer import (
    invert,
    min_max_normalize,
    normalize_metric,
)


class TestMinMaxNormalize:
    def test_empty(self):
        assert min_max_normalize([]) == []

    def test_single_value(self):
        assert min_max_normalize([42.0]) == [0.5]

    def test_all_equal(self):
        assert min_max_normalize([3.0, 3.0, 3.0]) == [0.5, 0.5, 0.5]

    def test_basic_range(self):
        out = min_max_normalize([0.0, 5.0, 10.0])
        assert out == [0.0, 0.5, 1.0]

    def test_min_max_edges(self):
        out = min_max_normalize([1.0, 2.0, 3.0])
        assert out[0] == 0.0
        assert out[-1] == 1.0

    def test_negative_values(self):
        out = min_max_normalize([-10.0, 0.0, 10.0])
        assert out == [0.0, 0.5, 1.0]


class TestInvert:
    def test_empty(self):
        assert invert([]) == []

    def test_basic(self):
        assert invert([0.0, 0.5, 1.0]) == [1.0, 0.5, 0.0]


class TestNormalizeMetric:
    def test_empty(self):
        assert normalize_metric([]) == []

    def test_none_becomes_zero(self):
        # None → 0.0 avant min-max
        out = normalize_metric([None, 5.0, 10.0])
        assert out == [0.0, 0.5, 1.0]

    def test_all_none(self):
        # Tous à 0.0 → tous égaux → tous à 0.5
        out = normalize_metric([None, None])
        assert out == [0.5, 0.5]

    def test_inverted_basic(self):
        # [0.0, 5.0, 10.0] → min-max [0.0, 0.5, 1.0] → inversion [1.0, 0.5, 0.0]
        out = normalize_metric([0.0, 5.0, 10.0], inverted=True)
        assert out == [1.0, 0.5, 0.0]

    def test_inverted_preserves_length(self):
        out = normalize_metric([1.0, 2.0], inverted=True)
        assert len(out) == 2

    def test_mixed_none_and_inverted(self):
        out = normalize_metric([None, 10.0], inverted=True)
        # None → 0.0 ; min-max → [0.0, 1.0] ; inversion → [1.0, 0.0]
        assert out == [1.0, 0.0]
