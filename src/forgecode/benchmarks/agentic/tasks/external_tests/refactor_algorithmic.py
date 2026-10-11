# benchmarks/agentic/tasks/external_tests/refactor_algorithmic.py
# pylint: disable=import-error,import-outside-toplevel
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour refactor_algorithmic.

Vérifie que find_duplicates est correct ET performant (O(n)).
"""

import os
import time

class TestFindDuplicates:
    def test_empty(self):
        from duplicates import find_duplicates
        assert find_duplicates([]) == []

    def test_no_duplicates(self):
        from duplicates import find_duplicates
        assert find_duplicates([1, 2, 3]) == []

    def test_single_duplicate(self):
        from duplicates import find_duplicates
        assert find_duplicates([1, 2, 1]) == [1]

    def test_multiple_duplicates(self):
        from duplicates import find_duplicates
        result = find_duplicates([1, 2, 3, 2, 1, 4])
        assert sorted(result) == [1, 2], (
            f"Expected [1, 2] (any order), got {result}"
        )

    def test_order_preserved(self):
        """L'ordre de première occurrence OU de détection est accepté."""
        from duplicates import find_duplicates
        result = find_duplicates([5, 3, 5, 1, 3])
        # Accepte [5, 3] (1ère occurrence) ou [3, 5] (détection)
        assert sorted(result) == [3, 5], (
            f"Expected [3, 5] (any order), got {result}"
        )

    def test_duplicate_appears_once_in_result(self):
        """Un élément dupliqué ne doit apparaître qu'UNE fois."""
        from duplicates import find_duplicates
        assert find_duplicates([1, 1, 1, 1]) == [1]

    def test_all_duplicates(self):
        from duplicates import find_duplicates
        assert find_duplicates([2, 2, 3, 3, 4, 4]) == [2, 3, 4]

    def test_performance_on_large_input(self):
        """Test de performance : 10k éléments en < 0.5s (O(n))."""
        from duplicates import find_duplicates
        arr = list(range(10000)) + list(range(5000))
        start = time.time()
        result = find_duplicates(arr)
        elapsed = time.time() - start
        # O(n^2) sur 15k éléments > 30 secondes
        # O(n) < 1 seconde
        assert elapsed < 1.0, (
            f"find_duplicates took {elapsed:.2f}s for 15k elements. "
            f"Expected O(n) < 1s. This suggests O(n^2) algorithm."
        )
        assert len(result) == 5000


def test_file_exists():
    assert os.path.exists("duplicates.py")
