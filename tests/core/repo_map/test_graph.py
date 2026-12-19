# tests/core/repo_map/test_graph.py

"""Tests de build_repo_map_graph."""

from __future__ import annotations

from pathlib import Path

from forgecode.core.indexer import (
    ClassInfo,
    DependencyGraph,
    FileAnalysis,
    FunctionInfo,
    ImportInfo,
)
from forgecode.core.repo_map.graph import build_repo_map_graph



def _make_analysis(
    path: str,
    functions: tuple[FunctionInfo, ...] = (),
    classes: tuple[ClassInfo, ...] = (),
    imports: tuple[ImportInfo, ...] = (),
) -> FileAnalysis:
    """Construit un FileAnalysis minimal pour les tests."""
    return FileAnalysis(
        path=path,
        module_doc=None,
        imports=imports,
        functions=functions,
        classes=classes,
    )


def _fn(name: str, lineno: int = 1) -> FunctionInfo:
    return FunctionInfo(
        name=name,
        lineno=lineno,
        args=(),
        returns=None,
        docstring=None,
    )


def test_empty_analyses_empty_graph() -> None:
    dep = DependencyGraph(nodes=(), edges=(), cycles=())
    graph = build_repo_map_graph([], dep)
    assert graph.nodes == ()
    assert graph.edges == ()
    assert graph.symbols_by_file == {}
    assert graph.cycles == ()


def test_symbols_extracted_from_functions_and_classes() -> None:
    analysis = _make_analysis(
        "a.py",
        functions=(_fn("f", 1),),
        classes=(
            ClassInfo(
                name="C",
                lineno=5,
                bases=(),
                methods=(_fn("m", 6),),
                docstring=None,
            ),
        ),
    )
    dep = DependencyGraph(nodes=("a.py",), edges=(), cycles=())
    graph = build_repo_map_graph([analysis], dep)

    symbols = graph.symbols_by_file["a.py"]
    names = [s.name for s in symbols]
    kinds = [s.kind for s in symbols]
    assert names == ["f", "C", "C.m"]
    assert kinds == ["function", "class", "method"]


def test_signature_with_return_type() -> None:
    analysis = _make_analysis(
        "a.py",
        functions=(
            FunctionInfo(
                name="f",
                lineno=1,
                args=("x", "y"),
                returns="int",
                docstring=None,
            ),
        ),
    )
    dep = DependencyGraph(nodes=("a.py",), edges=(), cycles=())
    graph = build_repo_map_graph([analysis], dep)
    sig = graph.symbols_by_file["a.py"][0].signature
    assert sig == "def f(x, y) -> int"


def test_import_edges_from_dep_graph() -> None:
    a = _make_analysis("a.py")
    b = _make_analysis("b.py")
    dep = DependencyGraph(
        nodes=("a.py", "b.py"),
        edges=(("a.py", "b.py"),),
        cycles=(),
    )
    graph = build_repo_map_graph([a, b], dep)
    assert len(graph.edges) == 1
    edge = graph.edges[0]
    assert edge.source == "a.py"
    assert edge.target == "b.py"
    assert edge.kind == "import"


def test_import_edges_method() -> None:
    a = _make_analysis("a.py")
    b = _make_analysis("b.py")
    dep = DependencyGraph(
        nodes=("a.py", "b.py"),
        edges=(("a.py", "b.py"),),
        cycles=(),
    )
    graph = build_repo_map_graph([a, b], dep)
    assert graph.import_edges() == (("a.py", "b.py"),)


def test_cycles_preserved() -> None:
    dep = DependencyGraph(
        nodes=("a.py", "b.py"),
        edges=(("a.py", "b.py"), ("b.py", "a.py")),
        cycles=(("a.py", "b.py"),),
    )
    graph = build_repo_map_graph([], dep)
    assert graph.cycles == (("a.py", "b.py"),)


def test_call_edge_unique_target(tmp_path: Path) -> None:
    # Crée deux fichiers réels : a.py appelle helper(), b.py définit helper().
    a = tmp_path / "a.py"
    a.write_text("def caller():\n    helper()\n", encoding="utf-8")
    b = tmp_path / "b.py"
    b.write_text("def helper():\n    pass\n", encoding="utf-8")

    # Chemins absolus (le CallExtractor ouvre les fichiers réels).
    analysis_a = _make_analysis(
        str(a),
        functions=(_fn("caller", 1),),
    )
    analysis_b = _make_analysis(
        str(b),
        functions=(_fn("helper", 1),),
    )
    dep = DependencyGraph(
        nodes=(str(a), str(b)),
        edges=(),
        cycles=(),
    )
    graph = build_repo_map_graph([analysis_a, analysis_b], dep)

    call_edges = [e for e in graph.edges if e.kind == "call"]
    assert len(call_edges) == 1
    assert call_edges[0].source == str(a)
    assert call_edges[0].target == str(b)


def test_call_edge_ambiguous_ignored(tmp_path: Path) -> None:
    # Deux fichiers définissent `helper` → appel ambigu → pas d'edge.
    a = tmp_path / "a.py"
    a.write_text("def caller():\n    helper()\n", encoding="utf-8")
    b = tmp_path / "b.py"
    b.write_text("def helper():\n    pass\n", encoding="utf-8")
    c = tmp_path / "c.py"
    c.write_text("def helper():\n    pass\n", encoding="utf-8")

    analyses = [
        _make_analysis(str(a), functions=(_fn("caller", 1),)),
        _make_analysis(str(b), functions=(_fn("helper", 1),)),
        _make_analysis(str(c), functions=(_fn("helper", 1),)),
    ]
    dep = DependencyGraph(
        nodes=(str(a), str(b), str(c)),
        edges=(),
        cycles=(),
    )
    graph = build_repo_map_graph(analyses, dep)

    call_edges = [e for e in graph.edges if e.kind == "call"]
    assert call_edges == []


def test_call_edge_same_file_ignored(tmp_path: Path) -> None:
    # a.py appelle une fonction définie dans a.py → self-loop → ignoré.
    a = tmp_path / "a.py"
    a.write_text(
        "def caller():\n    helper()\n"
        "def helper():\n    pass\n",
        encoding="utf-8",
    )
    analysis = _make_analysis(
        str(a),
        functions=(_fn("caller", 1), _fn("helper", 3)),
    )
    dep = DependencyGraph(
        nodes=(str(a),),
        edges=(),
        cycles=(),
    )
    graph = build_repo_map_graph([analysis], dep)

    call_edges = [e for e in graph.edges if e.kind == "call"]
    assert call_edges == []


def test_call_edge_unknown_target_ignored(tmp_path: Path) -> None:
    # a.py appelle `unknown()` qui n'est défini nulle part.
    a = tmp_path / "a.py"
    a.write_text("def caller():\n    unknown()\n", encoding="utf-8")
    analysis = _make_analysis(
        str(a),
        functions=(_fn("caller", 1),),
    )
    dep = DependencyGraph(
        nodes=(str(a),),
        edges=(),
        cycles=(),
    )
    graph = build_repo_map_graph([analysis], dep)

    call_edges = [e for e in graph.edges if e.kind == "call"]
    assert call_edges == []


def test_graph_frozen() -> None:
    import dataclasses
    import pytest

    dep = DependencyGraph(nodes=(), edges=(), cycles=())
    graph = build_repo_map_graph([], dep)
    with pytest.raises(dataclasses.FrozenInstanceError):
        graph.nodes = ()  # type: ignore[misc]


def test_nodes_union_analyses_and_dep_graph() -> None:
    a = _make_analysis("a.py")
    dep = DependencyGraph(
        nodes=("a.py", "b.py"),  # b.py sans analyse AST
        edges=(),
        cycles=(),
    )
    graph = build_repo_map_graph([a], dep)
    assert set(graph.nodes) == {"a.py", "b.py"}
