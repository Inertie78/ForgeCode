# benchmarks/agentic/tasks/external_tests/analysis_explore.py

# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# benchmarks/agentic/tasks/external_tests/analysis_explore.py

# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task analysis_explore."""

import pytest

from solution import normalize


def test_normalize_basic():
    result = normalize([1, 2, 3])
    assert result == pytest.approx([1 / 3, 2 / 3, 1.0])


def test_normalize_empty_list():
    assert normalize([]) == []


def test_normalize_none():
    assert normalize(None) == []


def test_normalize_all_zeros():
    assert normalize([0, 0, 0]) == [0.0, 0.0, 0.0]


def test_normalize_negative_values():
    # Les valeurs négatives doivent être normalisées par valeur absolue
    result = normalize([-1, -2, -3])
    assert result == pytest.approx([1 / 3, 2 / 3, 1.0])
