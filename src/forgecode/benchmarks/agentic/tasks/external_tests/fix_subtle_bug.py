# benchmarks/agentic/tasks/external_tests/fix_subtle_bug.py
# pylint: disable=import-error,import-outside-toplevel
# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour fix_subtle_bug.

Vérifie que binary_search ne boucle plus à l'infini et trouve
correctement la cible dans tous les cas.
"""

import os

class TestBinarySearch:
    def test_target_at_start(self):
        from buggy_search import binary_search
        assert binary_search([1, 2, 3, 4, 5], 1) == 0

    def test_target_at_end(self):
        """Ce test échoue avec le bug (boucle infinie)."""
        from buggy_search import binary_search
        assert binary_search([1, 2, 3, 4, 5], 5) == 4

    def test_target_in_middle(self):
        from buggy_search import binary_search
        assert binary_search([1, 2, 3, 4, 5], 3) == 2

    def test_target_not_found(self):
        from buggy_search import binary_search
        assert binary_search([1, 2, 3, 4, 5], 99) == -1

    def test_target_not_found_middle(self):
        """Test de non-boucle infinie avec cible absente."""
        from buggy_search import binary_search
        assert binary_search([1, 3, 5, 7, 9], 4) == -1

    def test_empty_list(self):
        from buggy_search import binary_search
        assert binary_search([], 1) == -1

    def test_single_element_found(self):
        from buggy_search import binary_search
        assert binary_search([42], 42) == 0

    def test_single_element_not_found(self):
        from buggy_search import binary_search
        assert binary_search([42], 99) == -1

    def test_large_list(self):
        """Test sur une grande liste pour détecter les boucles infinies."""
        from buggy_search import binary_search
        arr = list(range(1000))
        assert binary_search(arr, 0) == 0
        assert binary_search(arr, 999) == 999
        assert binary_search(arr, 500) == 500
        assert binary_search(arr, 1000) == -1


def test_file_exists():
    assert os.path.exists("buggy_search.py")
