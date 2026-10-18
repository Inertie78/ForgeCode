# tests/core/test_context_tokenizer.py

"""Tests for core.context.tokenizer."""

import pytest

from forgecode.core.context.tokenizer import (
    HeuristicEstimator,
    TokenBudget,
    get_default_estimator,
)


class TestHeuristicEstimator:
    def test_empty_string_returns_zero(self):
        assert HeuristicEstimator().estimate("") == 0

    def test_whitespace_only_is_not_empty(self):
        # Whitespace pur n'est pas vide : il coûte des caractères,
        # donc des tokens BPE. Le contrat est "ne jamais sous-estimer".
        # Le ContextBuilder filtre le whitespace AVANT d'appeler
        # le tokenizer (voir `if not content.strip(): continue`).
        assert HeuristicEstimator().estimate("   \n\n\t  ") > 0

    def test_ratio_constants_are_pinned(self):
        # Ces valeurs sont calibrées sur ~800 fichiers Python (voir
        # docstring de HeuristicEstimator). Si on les change, ce test
        # échoue explicitement → on décide consciemment.
        assert HeuristicEstimator.WORDS_PER_TOKEN_RATIO == 2.8
        assert HeuristicEstimator.CHARS_PER_TOKEN_RATIO == 4

    def test_single_word(self):
        # 1 word → by_words = int(1 * 2.8) = 2
        # 1 char (a) → by_chars = 0
        # max = 2
        assert HeuristicEstimator().estimate("a") == 2

    def test_short_text(self):
        text = "hello world"
        # by_words = int(2 * 2.8) = 5
        # by_chars = 11 // 4 = 2
        # max = 5
        assert HeuristicEstimator().estimate(text) == 5

    def test_returns_max_of_two_floors(self):
        # 28 chars, 1 mot → by_words = int(1 * 2.8) = 2
        #                 → by_chars = 28 // 4 = 7
        #                 → max = 7
        text = "a" * 28
        assert HeuristicEstimator().estimate(text) == 7

    def test_words_floor_wins_for_dense_code(self):
        # Texte dense en mots courts → by_words doit gagner
        text = "a b c d e f g h i j k l m n o p q r s t"
        by_words = int(20 * 2.8)  # 56
        by_chars = len(text) // 4  # 39 // 4 = 9
        assert HeuristicEstimator().estimate(text) == max(by_words, by_chars)

    def test_chars_floor_wins_for_long_identifiers(self):
        # Un identifiant très long : peu de mots mais beaucoup de chars
        text = "a" * 100
        by_words = int(1 * 2.8)  # 2
        by_chars = 100 // 4  # 25
        assert HeuristicEstimator().estimate(text) == max(by_words, by_chars)

    def test_monotonic_with_appended_text(self):
        est = HeuristicEstimator()
        a = est.estimate("hello world")
        b = est.estimate("hello world hello world")
        assert b >= a

    def test_never_zero_for_non_empty(self):
        est = HeuristicEstimator()
        for text in [
            "x",
            "ab",
            "hello",
            "a b c d e f g h i j",
            "α",          # Unicode grec
            "日本語",       # Unicode CJK
        ]:
            assert est.estimate(text) > 0

    def test_code_sample_uses_words_floor(self):
        # Extrait typique de code Python
        text = (
            "def foo(self, x: int) -> list[str]:\n"
            "    return [str(i) for i in range(x)]\n"
        )
        expected_words = int(len(text.split()) * HeuristicEstimator.WORDS_PER_TOKEN_RATIO)
        expected_chars = len(text) // HeuristicEstimator.CHARS_PER_TOKEN_RATIO
        expected = max(expected_words, expected_chars)
        assert HeuristicEstimator().estimate(text) == expected


class TestTokenBudget:
    def test_effective_with_defaults(self):
        b = TokenBudget(max_tokens=4096)
        # 4096 * 0.6 * 0.85 = 2088.96 → 2088
        assert b.effective == 2088

    def test_effective_with_custom_ratio(self):
        b = TokenBudget(max_tokens=1000, context_ratio=0.5)
        # 1000 * 0.5 * 0.85 = 425
        assert b.effective == 425

    def test_effective_with_no_margin(self):
        b = TokenBudget(max_tokens=1000, context_ratio=1.0, safety_margin=0.0)
        assert b.effective == 1000

    def test_effective_is_monotonic_with_max_tokens(self):
        # Augmenter max_tokens ne peut qu'augmenter le budget effectif
        b_small = TokenBudget(max_tokens=1000)
        b_large = TokenBudget(max_tokens=2000)
        assert b_large.effective > b_small.effective

    def test_fits_true(self):
        b = TokenBudget(max_tokens=1000)
        assert b.fits(tokens=100, used=0)

    def test_fits_false(self):
        b = TokenBudget(max_tokens=1000)
        assert not b.fits(tokens=10000, used=0)

    def test_fits_at_exact_boundary(self):
        b = TokenBudget(max_tokens=1000)
        # Un fit exact au budget est valide
        assert b.fits(tokens=b.effective, used=0)

    def test_remaining(self):
        b = TokenBudget(max_tokens=1000)
        assert b.remaining(used=0) == b.effective
        assert b.remaining(used=b.effective) == 0
        assert b.remaining(used=b.effective + 100) == 0

    def test_invalid_max_tokens(self):
        with pytest.raises(ValueError):
            TokenBudget(max_tokens=0)
        with pytest.raises(ValueError):
            TokenBudget(max_tokens=-1)

    def test_invalid_context_ratio(self):
        with pytest.raises(ValueError):
            TokenBudget(max_tokens=100, context_ratio=0.0)
        with pytest.raises(ValueError):
            TokenBudget(max_tokens=100, context_ratio=1.5)

    def test_invalid_safety_margin(self):
        with pytest.raises(ValueError):
            TokenBudget(max_tokens=100, safety_margin=-0.1)
        with pytest.raises(ValueError):
            TokenBudget(max_tokens=100, safety_margin=1.0)


class TestGetDefaultEstimator:
    def test_returns_estimator(self):
        est = get_default_estimator()
        assert hasattr(est, "estimate")
        assert est.estimate("hello world") > 0

    def test_cascade_returns_valid_estimator(self):
        # Le type dépend de la présence de tiktoken, mais l'API doit
        # toujours fonctionner, et le comportement doit être cohérent.
        est = get_default_estimator()
        assert est.estimate("hello world") > 0
        assert est.estimate("") == 0

    def test_fallback_when_tiktoken_absent(self):
        """Vérifie que get_default_estimator() retombe sur
        HeuristicEstimator quand tiktoken n'est pas disponible.

        Le test détecte la présence de tiktoken via importlib (pas
        d'import direct) pour éviter un warning Pylance inutile.
        """
        import importlib.util

        est = get_default_estimator()

        if importlib.util.find_spec("tiktoken") is None:
            # tiktoken absent → cascade doit retourner HeuristicEstimator
            assert isinstance(est, HeuristicEstimator)
        else:
            # tiktoken présent → cascade retourne TiktokenEstimator
            from forgecode.core.context.tokenizer import TiktokenEstimator
            assert isinstance(est, TiktokenEstimator)
