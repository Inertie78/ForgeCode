# benchmarks/agentic/tasks/external_tests/debug_complex.py

# pylint: disable=import-error  # module 'solution' injecté dynamiquement
# benchmarks/agentic/tasks/external_tests/debug_complex.py

# pyright: reportMissingImports=false

"""Tests externes (vérité terrain) pour la task debug_complex."""

from solution import is_prime


def test_is_prime_small():
    assert is_prime(2) is True
    assert is_prime(3) is True
    assert is_prime(4) is False


def test_is_prime_composites():
    assert is_prime(25) is False
    assert is_prime(49) is False
    assert is_prime(121) is False


def test_is_prime_large_prime():
    # 10000000019 est un grand premier (10^10 + 19)
    # → l'algo naïf (while i < n) timeout sur 30s
    assert is_prime(10000000019) is True
