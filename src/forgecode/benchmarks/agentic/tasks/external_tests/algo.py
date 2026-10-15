# benchmarks/agentic/tasks/external_tests/algo.py

# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task algo (quicksort)."""
from solution import quicksort


def test_quicksort_empty():
    assert quicksort([]) == []


def test_quicksort_single():
    assert quicksort([1]) == [1]


def test_quicksort_sorted():
    assert quicksort([1, 2, 3]) == [1, 2, 3]


def test_quicksort_reverse():
    assert quicksort([3, 2, 1]) == [1, 2, 3]


def test_quicksort_does_not_mutate_input():
    arr = [3, 1, 2]
    quicksort(arr)
    assert arr == [3, 1, 2]
