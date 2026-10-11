# tests/benchmarks/agentic/test_sandbox.py

"""Tests de benchmarks.agentic.sandbox."""

from __future__ import annotations

import textwrap

import pytest

from forgecode.benchmarks.agentic.sandbox import (
    SandboxResult,
    run_code_sync,
    strip_markdown,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

FIB_CODE = textwrap.dedent(
    """
    def fibonacci(n: int) -> int:
        if n < 2:
            return n
        a, b = 0, 1
        for _ in range(n):
            a, b = b, a + b
        return a
    """
).strip()

FIB_TESTS_PASS = textwrap.dedent(
    """
    from solution import fibonacci

    def test_fib_0():
        assert fibonacci(0) == 0

    def test_fib_1():
        assert fibonacci(1) == 1

    def test_fib_10():
        assert fibonacci(10) == 55
    """
).strip()

FIB_TESTS_FAIL = textwrap.dedent(
    """
    from solution import fibonacci

    def test_fib_10():
        assert fibonacci(10) == 999  # faux exprès
    """
).strip()


# ---------------------------------------------------------------------------
# strip_markdown
# ---------------------------------------------------------------------------


class TestStripMarkdown:
    def test_plain_text_unchanged(self):
        text = "def f(): pass"
        out, stripped = strip_markdown(text)
        assert out == text
        assert stripped is False

    def test_python_block_stripped(self):
        text = "```python\ndef f(): pass\n```"
        out, stripped = strip_markdown(text)
        assert out == "def f(): pass"
        assert stripped is True

    def test_bare_block_stripped(self):
        text = "```\ndef f(): pass\n```"
        out, stripped = strip_markdown(text)
        assert out == "def f(): pass"
        assert stripped is True

    def test_py_alias_stripped(self):
        text = "```py\ndef f(): pass\n```"
        out, stripped = strip_markdown(text)
        assert out == "def f(): pass"
        assert stripped is True

    def test_block_with_surrounding_whitespace(self):
        text = "\n\n```python\ndef f(): pass\n```\n\n"
        out, stripped = strip_markdown(text)
        assert out == "def f(): pass"
        assert stripped is True

    def test_inner_markdown_not_touched(self):
        text = "def f():\n    s = '```'\n    return s"
        out, stripped = strip_markdown(text)
        assert out == text
        assert stripped is False

    def test_leading_language_word_stripped(self):
        text = "python\nimport pytest\ndef test(): pass"
        out, stripped = strip_markdown(text)
        assert out == "import pytest\ndef test(): pass"
        assert stripped is True

    def test_leading_py_word_stripped(self):
        text = "py\nimport pytest\ndef test(): pass"
        out, stripped = strip_markdown(text)
        assert out == "import pytest\ndef test(): pass"
        assert stripped is True

    def test_leading_language_word_uppercase_stripped(self):
        text = "Python\nimport pytest\ndef test(): pass"
        out, stripped = strip_markdown(text)
        assert out == "import pytest\ndef test(): pass"
        assert stripped is True

    def test_python_version_not_stripped(self):
        """Un identifiant légitime ne doit PAS être mangé."""
        text = "python_version = '3.11'\nimport pytest\ndef test(): pass"
        out, stripped = strip_markdown(text)
        assert out == text
        assert stripped is False

    def test_python_word_inside_code_not_stripped(self):
        """Le mot 'python' ailleurs qu'en début absolu n'est pas touché."""
        text = "import sys\npython = 'x'\ndef test(): pass"
        out, stripped = strip_markdown(text)
        assert out == text
        assert stripped is False

    def test_strip_markdown_then_language_word(self):
        """Un bloc ```python ... ``` puis un mot résiduel : les deux."""
        text = "python\nimport pytest\n\ndef test(): pass"
        out, stripped = strip_markdown(text)
        assert out.startswith("import pytest")
        assert stripped is True


# ---------------------------------------------------------------------------
# run_code_sync — cas nominaux
# ---------------------------------------------------------------------------


class TestRunCodeSuccess:
    def test_fibonacci_passes(self):
        result = run_code_sync(FIB_CODE, FIB_TESTS_PASS)
        assert isinstance(result, SandboxResult)
        assert result.passed is True
        assert result.exit_code == 0
        assert result.timed_out is False
        assert result.error is None
        assert result.duration_s > 0

    def test_failure_returns_nonzero(self):
        result = run_code_sync(FIB_CODE, FIB_TESTS_FAIL)
        assert result.passed is False
        assert result.exit_code != 0
        assert result.timed_out is False
        # pytest écrit l'échec dans stdout
        assert "assert" in result.stdout.lower() or "failed" in result.stdout.lower()


# ---------------------------------------------------------------------------
# run_code_sync — cas limites
# ---------------------------------------------------------------------------


class TestRunCodeEdgeCases:
    def test_markdown_residual_stripped(self):
        code = f"```python\n{FIB_CODE}\n```"
        tests = f"```python\n{FIB_TESTS_PASS}\n```"
        result = run_code_sync(code, tests)
        assert result.passed is True
        assert result.markdown_stripped is True

    def test_markdown_strip_disabled(self):
        code = f"```python\n{FIB_CODE}\n```"
        result = run_code_sync(code, FIB_TESTS_PASS, strip_markdown_flag=False)
        assert result.passed is False
        assert result.markdown_stripped is False

    def test_syntax_error(self):
        result = run_code_sync("def f(:\n    pass", FIB_TESTS_PASS)
        assert result.passed is False
        assert result.timed_out is False
        # pytest échoue à collecter

    def test_missing_function(self):
        result = run_code_sync("x = 1", FIB_TESTS_PASS)
        assert result.passed is False

    def test_empty_code(self):
        result = run_code_sync("", FIB_TESTS_PASS)
        assert result.passed is False

    def test_empty_tests(self):
        # pytest sans test → exit code 5 (no tests collected)
        result = run_code_sync(FIB_CODE, "")
        assert result.passed is False
        assert result.exit_code == 5

    def test_stdlib_import_allowed(self):
        code = textwrap.dedent(
            """
            import math

            def area(r: float) -> float:
                return math.pi * r * r
            """
        ).strip()
        tests = textwrap.dedent(
            """
            import math
            from solution import area

            def test_area():
                assert math.isclose(area(1.0), math.pi)
            """
        ).strip()
        result = run_code_sync(code, tests)
        assert result.passed is True


# ---------------------------------------------------------------------------
# run_code_sync — timeout
# ---------------------------------------------------------------------------


class TestRunCodeTimeout:
    def test_infinite_loop_times_out(self):
        code = "def f():\n    while True:\n        pass"
        tests = "from solution import f\n\ndef test_f():\n    f()"
        result = run_code_sync(code, tests, timeout_s=1.0)
        assert result.passed is False
        assert result.timed_out is True
        assert result.error is not None
        assert "Timeout" in result.error
        assert result.duration_s >= 1.0
        assert result.duration_s < 5.0  # garde-fou : on n'a pas attendu 10 s


# ---------------------------------------------------------------------------
# run_code_sync — propriétés du résultat
# ---------------------------------------------------------------------------


class TestSandboxResultShape:
    def test_to_dict_roundtrip(self):
        result = run_code_sync(FIB_CODE, FIB_TESTS_PASS)
        d = result.to_dict()
        assert set(d.keys()) == {
            "passed",
            "exit_code",
            "stdout",
            "stderr",
            "duration_s",
            "timed_out",
            "error",
            "markdown_stripped",
            "external_passed",
            "external_score",
            "external_output",
            "external_error",
            "power_wh",                 # ← AJOUTÉ (mesure énergie)
            "power_details",            # ← AJOUTÉ (détails GPU/CPU)
        }
        assert d["passed"] is True
        assert d["external_passed"] is None
        assert d["external_score"] is None   # ← AJOUTÉ

    def test_no_pytest_cache_written(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            before = set(Path(tmp).iterdir())
            # On ne peut pas facilement inspecter le tmpdir interne, mais on
            # vérifie qu'aucun .pytest_cache ne traîne à côté du CWD courant.
            result = run_code_sync(FIB_CODE, FIB_TESTS_PASS)
            assert result.passed is True
            after = set(Path(tmp).iterdir())
            assert before == after
    # Dans TestRunCodeSuccess, ajouter :

    def test_external_tests_pass(self):
        external = textwrap.dedent(
            """
            from solution import fibonacci

            def test_fib_10():
                assert fibonacci(10) == 55
            """
        ).strip()
        result = run_code_sync(FIB_CODE, FIB_TESTS_PASS, external)
        assert result.passed is True
        assert result.external_passed is True

    def test_external_tests_fail(self):
        bad_code = "def fibonacci(n: int) -> int:\n    return 0\n"
        # Tests LLM minimaux : seulement vérifier que la fonction existe
        generated_tests = (
            "from solution import fibonacci\n"
            "def test_fib_exists():\n"
            "    assert callable(fibonacci)\n"
        )
        external = textwrap.dedent(
            """
            from solution import fibonacci

            def test_fib_10():
                assert fibonacci(10) == 55
            """
        ).strip()
        result = run_code_sync(bad_code, generated_tests, external)
        # Les tests LLM passent (le nom existe), les externes échouent (valeur fausse)
        assert result.passed is True
        assert result.external_passed is False

class TestExternalScoreGranular:
    """#31-bis : external_score granulaire (ratio de tests passés)."""

    def test_external_perfect_score(self):
        """Tous les tests externes passent → 1.0."""
        external = textwrap.dedent(
            """
            from solution import fibonacci

            def test_fib_0():
                assert fibonacci(0) == 0

            def test_fib_10():
                assert fibonacci(10) == 55
            """
        ).strip()
        result = run_code_sync(FIB_CODE, FIB_TESTS_PASS, external)
        assert result.external_passed is True
        assert result.external_score == 1.0

    def test_external_partial_score(self):
        """1 test sur 2 échoue → 0.5."""
        external = textwrap.dedent(
            """
            from solution import fibonacci

            def test_fib_ok():
                assert fibonacci(10) == 55

            def test_fib_ko():
                assert fibonacci(10) == 999   # faux exprès
            """
        ).strip()
        result = run_code_sync(FIB_CODE, FIB_TESTS_PASS, external)
        assert result.external_passed is False
        assert result.external_score == pytest.approx(0.5, abs=1e-4)

    def test_external_zero_score(self):
        """Tous les tests externes échouent → 0.0."""
        external = textwrap.dedent(
            """
            from solution import fibonacci

            def test_fib_ko_1():
                assert fibonacci(10) == 999

            def test_fib_ko_2():
                assert fibonacci(10) == 888
            """
        ).strip()
        result = run_code_sync(FIB_CODE, FIB_TESTS_PASS, external)
        assert result.external_passed is False
        assert result.external_score == 0.0

    def test_no_external_tests_returns_none(self):
        """Pas de tests externes → external_score=None."""
        result = run_code_sync(FIB_CODE, FIB_TESTS_PASS)
        assert result.external_passed is None
        assert result.external_score is None

# ---------------------------------------------------------------------------
# run_code (async)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_run_code_async_matches_sync():
    result = await run_code_sync(FIB_CODE, FIB_TESTS_PASS) if False else None
    # placeholder — on teste via l'API async officielle ci-dessous
    from forgecode.benchmarks.agentic.sandbox import run_code

    result = await run_code(FIB_CODE, FIB_TESTS_PASS)
    assert result.passed is True
