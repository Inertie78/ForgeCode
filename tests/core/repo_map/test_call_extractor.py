# tests/core/repo_map/test_call_extractor.py

"""Tests du CallExtractor."""

from __future__ import annotations

from forgecode.core.repo_map.call_extractor import CallExtractor
from forgecode.core.repo_map.models import CallRef


def test_extract_simple_function() -> None:
    src = "def f():\n    g()\n"
    calls = CallExtractor().extract(src, "a.py")
    assert calls == (CallRef("a.py", "f", "g", 2),)


def test_extract_method_in_class() -> None:
    src = (
        "class C:\n"
        "    def m(self):\n"
        "        self.helper()\n"
    )
    calls = CallExtractor().extract(src, "a.py")
    assert calls == (CallRef("a.py", "C.m", "helper", 3),)


def test_extract_nested_functions_keep_qualname() -> None:
    src = (
        "def outer():\n"
        "    def inner():\n"
        "        helper()\n"
        "    inner()\n"
    )
    calls = CallExtractor().extract(src, "a.py")
    # `helper` appelé depuis `outer.inner`, `inner` appelé depuis `outer`.
    assert CallRef("a.py", "outer.inner", "helper", 3) in calls
    assert CallRef("a.py", "outer", "inner", 4) in calls


def test_extract_attribute_uses_last_segment() -> None:
    src = "def f():\n    obj.do_something()\n"
    calls = CallExtractor().extract(src, "a.py")
    assert calls == (CallRef("a.py", "f", "do_something", 2),)


def test_extract_chained_attribute() -> None:
    src = "def f():\n    a.b.c()\n"
    calls = CallExtractor().extract(src, "a.py")
    assert calls == (CallRef("a.py", "f", "c", 2),)


def test_extract_ignores_builtins() -> None:
    src = "def f():\n    print(len([1, 2]))\n"
    calls = CallExtractor().extract(src, "a.py")
    # `print` et `len` sont des builtins → exclus.
    # Aucun autre appel dans le source.
    assert calls == ()


def test_extract_ignores_module_level_calls() -> None:
    src = "f()\ndef g():\n    h()\n"
    calls = CallExtractor().extract(src, "a.py")
    # `f()` au niveau module : pas de caller → ignoré.
    assert calls == (CallRef("a.py", "g", "h", 3),)


def test_extract_ignores_call_of_call() -> None:
    src = "def f():\n    get_fn()()\n"
    calls = CallExtractor().extract(src, "a.py")
    # `get_fn()` est collecté ; l'appel externe `(...)()` n'a pas de
    # cible résolvable → ignoré.
    assert calls == (CallRef("a.py", "f", "get_fn", 2),)


def test_extract_async_function() -> None:
    src = (
        "async def f():\n"
        "    await g()\n"
    )
    calls = CallExtractor().extract(src, "a.py")
    assert calls == (CallRef("a.py", "f", "g", 2),)


def test_extract_non_python_returns_empty() -> None:
    calls = CallExtractor().extract("function f() {}", "a.ts")
    assert calls == ()


def test_extract_syntax_error_returns_empty() -> None:
    calls = CallExtractor().extract("def f(:\n", "a.py")
    assert calls == ()


def test_extract_deterministic_order() -> None:
    src = (
        "def b():\n"
        "    z()\n"
        "    a()\n"
        "def a():\n"
        "    m()\n"
    )
    calls = CallExtractor().extract(src, "a.py")
    # Ordre : (lineno, caller_name, callee_name).
    assert calls == (
        CallRef("a.py", "b", "z", 2),
        CallRef("a.py", "b", "a", 3),
        CallRef("a.py", "a", "m", 5),
    )


def test_extract_empty_source() -> None:
    assert CallExtractor().extract("", "a.py") == ()


def test_extract_only_comments() -> None:
    assert CallExtractor().extract("# nothing\n", "a.py") == ()


def test_extract_multiple_calls_same_line() -> None:
    src = "def f():\n    a(); b()\n"
    calls = CallExtractor().extract(src, "a.py")
    # Même lineno → tri par callee_name.
    assert calls == (
        CallRef("a.py", "f", "a", 2),
        CallRef("a.py", "f", "b", 2),
    )
