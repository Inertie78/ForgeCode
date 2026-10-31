# tests/core/indexer/test_dependency_mapper.py

"""Tests for ``DependencyMapper``."""

from __future__ import annotations

import dataclasses

from forgecode.core.indexer import (
    DependencyGraph,
    DependencyMapper,
    FileAnalysis,
    ImportInfo,
)


# ─────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────

def _analysis(
    path: str,
    *,
    imports: tuple[ImportInfo, ...] = (),
) -> FileAnalysis:
    return FileAnalysis(
        path=path,
        module_doc=None,
        imports=imports,
        functions=(),
        classes=(),
    )


def _imp(module: str, *names: str, lineno: int = 1) -> ImportInfo:
    return ImportInfo(module=module, names=tuple(names), lineno=lineno)

def _imp_with_level(
    module: str,
    *names: str,
    lineno: int = 1,
    level: int = 0,
) -> ImportInfo:
    return ImportInfo(
        module=module,
        names=tuple(names),
        lineno=lineno,
        level=level,
    )

# ─────────────────────────────────────────────────────────────────────
# Basic graphs
# ─────────────────────────────────────────────────────────────────────

def test_two_files_one_import() -> None:
    graph = DependencyMapper().build([
        _analysis("a.py", imports=(_imp("b"),)),
        _analysis("b.py"),
    ])

    assert graph.nodes == ("a.py", "b.py")
    assert graph.edges == (("a.py", "b.py"),)
    assert graph.cycles == ()


def test_chain_of_three_files() -> None:
    graph = DependencyMapper().build([
        _analysis("a.py", imports=(_imp("b"),)),
        _analysis("b.py", imports=(_imp("c"),)),
        _analysis("c.py"),
    ])

    assert graph.edges == (
        ("a.py", "b.py"),
        ("b.py", "c.py"),
    )
    assert graph.cycles == ()


# ─────────────────────────────────────────────────────────────────────
# Cycles
# ─────────────────────────────────────────────────────────────────────

def test_cycle_detected() -> None:
    graph = DependencyMapper().build([
        _analysis("a.py", imports=(_imp("b"),)),
        _analysis("b.py", imports=(_imp("a"),)),
    ])

    assert graph.edges == (
        ("a.py", "b.py"),
        ("b.py", "a.py"),
    )
    assert graph.cycles == (("a.py", "b.py"),)


def test_self_import_does_not_create_edge() -> None:
    graph = DependencyMapper().build([
        _analysis("a.py", imports=(_imp("a"),)),
    ])

    assert graph.edges == ()
    assert graph.cycles == ()


# ─────────────────────────────────────────────────────────────────────
# Unresolved imports
# ─────────────────────────────────────────────────────────────────────

def test_unresolved_import_is_ignored() -> None:
    graph = DependencyMapper().build([
        _analysis("a.py", imports=(_imp("does_not_exist"),)),
    ])

    assert graph.nodes == ("a.py",)
    assert graph.edges == ()
    assert graph.cycles == ()


# ─────────────────────────────────────────────────────────────────────
# Empty project
# ─────────────────────────────────────────────────────────────────────

def test_empty_project_yields_empty_graph() -> None:
    graph = DependencyMapper().build([])

    assert graph.nodes == ()
    assert graph.edges == ()
    assert graph.cycles == ()


# ─────────────────────────────────────────────────────────────────────
# Dotted paths
# ─────────────────────────────────────────────────────────────────────

def test_dotted_from_import_resolves() -> None:
    graph = DependencyMapper().build([
        _analysis("app.py", imports=(_imp("pkg", "mod"),)),
        _analysis("pkg/mod.py"),
    ])

    assert graph.edges == (("app.py", "pkg/mod.py"),)


def test_dotted_import_resolves() -> None:
    graph = DependencyMapper().build([
        _analysis("app.py", imports=(_imp("pkg.mod"),)),
        _analysis("pkg/mod.py"),
    ])

    assert graph.edges == (("app.py", "pkg/mod.py"),)


# ─────────────────────────────────────────────────────────────────────
# Immutability
# ─────────────────────────────────────────────────────────────────────

def test_dependency_graph_is_frozen() -> None:
    graph = DependencyGraph(nodes=(), edges=(), cycles=())
    assert dataclasses.is_dataclass(graph)
    assert graph.__dataclass_params__.frozen is True  # type: ignore[attr-defined]

def test_relative_from_import_is_ignored() -> None:
    # ``from .config import x`` — level=1, must NOT create an edge,
    # even though ``config.py`` exists in the index.
    graph = DependencyMapper().build([
        _analysis(
            "base.py",
            imports=(_imp_with_level("config", "x", level=1),),
        ),
        _analysis("config.py"),
    ])

    assert graph.edges == ()
    assert graph.cycles == ()


def test_relative_bare_from_import_is_ignored() -> None:
    # ``from . import x`` — module="", level=1, must NOT create an edge.
    graph = DependencyMapper().build([
        _analysis(
            "base.py",
            imports=(_imp_with_level("", "x", level=1),),
        ),
        _analysis("x.py"),
    ])

    assert graph.edges == ()

def test_src_layout_absolute_import_resolves() -> None:
    # ``from forgecode.config import x`` must resolve to
    # ``src/forgecode/config.py`` even though the path is prefixed by ``src/``.
    graph = DependencyMapper().build([
        _analysis(
            "src/forgecode/cli/app.py",
            imports=(_imp("forgecode.config"),),
        ),
        _analysis("src/forgecode/config.py"),
    ])

    assert graph.edges == (
        ("src/forgecode/cli/app.py", "src/forgecode/config.py"),
    )

def test_stdlib_names_are_not_indexed() -> None:
    # `import logging` must not resolve to a project file named logging.py
    graph = DependencyMapper().build([
        _analysis("app.py", imports=(_imp("logging"),)),
        _analysis("logging.py"),
    ])

    assert graph.edges == ()


def test_from_import_does_not_fallback_to_name_match() -> None:
    # `from foo import main` must NOT create an edge to `main.py`
    # just because `main` is a common name.
    graph = DependencyMapper().build([
        _analysis("app.py", imports=(_imp("foo", "main"),)),
        _analysis("main.py"),
    ])

    assert graph.edges == ()
