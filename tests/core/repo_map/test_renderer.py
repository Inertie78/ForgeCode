# tests/core/repo_map/test_renderer.py

"""Tests des renderers (text + json)."""

from __future__ import annotations

import json

from forgecode.core.repo_map.budget import RepoMap
from forgecode.core.repo_map.models import SymbolNode
from forgecode.core.repo_map.renderer import render_json, render_text


def _sym(
    file: str,
    name: str,
    kind: str = "function",
    lineno: int = 1,
    sig: str | None = None,
) -> SymbolNode:
    return SymbolNode(
        file=file,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        lineno=lineno,
        signature=sig if sig is not None else f"def {name}()",
    )


def _map(
    files_included: tuple[str, ...] = ("a.py",),
    symbols: tuple[SymbolNode, ...] = (),
    scores: tuple[tuple[str, float], ...] = (("a.py", 0.5),),
    tokens_used: int = 100,
    tokens_budget: int = 2000,
) -> RepoMap:
    return RepoMap(
        root="root",
        tokens_budget=tokens_budget,
        tokens_used=tokens_used,
        files_total=len(files_included),
        files_included=files_included,
        files_dropped=(),
        symbols=symbols,
        pagerank_scores=scores,
        cycles=(),
    )


def test_render_text_empty() -> None:
    rm = _map(files_included=(), symbols=(), scores=())
    out = render_text(rm)
    assert "0 files" in out
    assert "0/2000 tokens" in out


def test_render_text_header_format() -> None:
    rm = _map()
    out = render_text(rm)
    first_line = out.splitlines()[0]
    assert first_line.startswith("# Repo Map (root)")
    assert "1 files" in first_line
    assert "100/2000 tokens" in first_line


def test_render_text_includes_file_and_score() -> None:
    s = (_sym("a.py", "fn"),)
    rm = _map(symbols=s, scores=(("a.py", 0.042),))
    out = render_text(rm)
    assert "a.py  [0.042]" in out
    assert "def fn()" in out


def test_render_text_method_indentation() -> None:
    syms = (
        _sym("a.py", "C", kind="class", lineno=1, sig="class C"),
        _sym("a.py", "C.m", kind="method", lineno=2, sig="def m(self)"),
    )
    rm = _map(symbols=syms)
    out = render_text(rm)
    lines = out.splitlines()
    class_line = next(line for line in lines if "class C" in line)
    method_line = next(line for line in lines if "def m" in line)
    assert class_line.startswith("  class C")
    assert method_line.startswith("    def m")


def test_render_text_internal_marker() -> None:
    syms = (
        _sym("a.py", "_internal", lineno=1, sig="def _internal()"),
        _sym("a.py", "public", lineno=2, sig="def public()"),
    )
    rm = _map(symbols=syms)
    out = render_text(rm)
    internal_line = next(
        line for line in out.splitlines() if "_internal" in line
    )
    public_line = next(
        line for line in out.splitlines() if "public" in line and "_internal" not in line
    )
    assert "# internal" in internal_line
    assert "# internal" not in public_line


def test_render_text_truncates_long_signature() -> None:
    long_sig = "def very_long(" + ", ".join(f"arg{i}" for i in range(50)) + ")"
    syms = (_sym("a.py", "very_long", sig=long_sig),)
    rm = _map(symbols=syms)
    out = render_text(rm)
    for line in out.splitlines():
        if "def very_long" in line:
            assert line.rstrip().endswith("...")
            break
    else:
        raise AssertionError("line with very_long not found")


def test_render_text_ends_with_newline() -> None:
    rm = _map()
    out = render_text(rm)
    assert out.endswith("\n")


def test_render_text_files_in_order() -> None:
    syms = (
        _sym("a.py", "fn_a", lineno=1),
        _sym("b.py", "fn_b", lineno=1),
    )
    rm = _map(
        files_included=("b.py", "a.py"),
        symbols=syms,
        scores=(("a.py", 0.5), ("b.py", 0.5)),
    )
    out = render_text(rm)
    # b.py doit apparaître avant a.py (ordre de files_included).
    idx_b = out.index("b.py  [")
    idx_a = out.index("a.py  [")
    assert idx_b < idx_a


def test_render_json_valid() -> None:
    s = (_sym("a.py", "fn"),)
    rm = _map(symbols=s)
    out = render_json(rm)
    parsed = json.loads(out)
    assert parsed["root"] == "root"
    assert parsed["tokens_budget"] == 2000
    assert parsed["files_included"] == ["a.py"]


def test_render_json_deterministic() -> None:
    s = (_sym("a.py", "fn"),)
    rm = _map(symbols=s)
    out1 = render_json(rm)
    out2 = render_json(rm)
    assert out1 == out2


def test_render_json_keys_sorted() -> None:
    rm = _map()
    out = render_json(rm)
    parsed = json.loads(out)
    # sort_keys=True garantit que les clés sont triées alphabétiquement.
    assert list(parsed.keys()) == sorted(parsed.keys())
