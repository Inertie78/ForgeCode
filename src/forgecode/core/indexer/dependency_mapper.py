# core/indexer/dependency_mapper.py

"""DependencyMapper — build an inter-module dependency graph.

Given a list of :class:`FileAnalysis` (one per Python file), produce a
:class:`DependencyGraph` describing which file imports which.

Design decisions (bloc 8, chantier 3):

- Module resolution is naive: a module ``foo`` resolves to the first
  analyzed file whose name (stem) or full dotted path matches ``foo``.
  ``__init__.py`` is not special-cased.
- Relative imports (``from . import x``) are ignored in v1.
- Cycles are detected via DFS (three-colors) and reported normalized,
  but do not block the build.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from typing import Final

from forgecode.core.indexer.analyzer import FileAnalysis
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# Names that must never be indexed as project modules: `import logging`
# in user code refers to the stdlib, never to a project file named
# logging.py.
_STDLIB_MODULES: Final[frozenset[str]] = frozenset(sys.stdlib_module_names)


# ─────────────────────────────────────────────────────────────────────
# Data model
# ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DependencyGraph:
    """Inter-module dependency graph.

    Attributes:
        nodes: Sorted tuple of file paths (POSIX, relative or absolute
            as supplied by the caller).
        edges: Sorted tuple of ``(source, target)`` pairs.
        cycles: Tuple of cycles, each cycle being a tuple of paths.
            A cycle ``A → B → A`` is reported as ``(A, B)``.
            Each cycle is normalized (rotation) to start with the
            lexicographically smallest path, and cycles are sorted.
    """

    nodes: tuple[str, ...]
    edges: tuple[tuple[str, str], ...]
    cycles: tuple[tuple[str, ...], ...]


# ─────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────

def _module_keys(path: str) -> tuple[str, ...]:
    """Return every dotted suffix a file path may resolve to.

    Example:
        ``pkg/mod.py``             → ``("mod", "pkg.mod")``
        ``src/pkg/mod.py``         → ``("mod", "src.pkg.mod", "pkg.mod")``
        ``src/forgecode/cli/app.py``
            → ``("app", "src.forgecode.cli.app",
                  "forgecode.cli.app", "cli.app")``

    Every suffix of the dotted path is produced so that both
    ``from pkg import mod`` and ``from forgecode.cli import app``
    resolve, regardless of the ``src/`` prefix convention.
    """
    no_ext, _ = os.path.splitext(path)
    parts = tuple(
        p for p in no_ext.replace("\\", "/").split("/") if p and p != "."
    )
    if not parts:
        return ()
    keys: list[str] = [parts[-1]]
    for i in range(len(parts) - 1):
        keys.append(".".join(parts[i:]))
    return tuple(dict.fromkeys(keys))


def _normalize_cycle(cycle: tuple[str, ...]) -> tuple[str, ...]:
    """Rotate ``cycle`` so it starts at its lexicographically smallest element."""
    if not cycle:
        return cycle
    start = min(range(len(cycle)), key=lambda i: cycle[i])
    return cycle[start:] + cycle[:start]


def _detect_cycles(
    adjacency: dict[str, list[str]],
) -> tuple[tuple[str, ...], ...]:
    """Return all cycles found in ``adjacency`` (normalized + sorted)."""
    white, gray, black = 0, 1, 2
    color: dict[str, int] = {node: white for node in adjacency}
    found: set[tuple[str, ...]] = set()
    path: list[str] = []

    def dfs(node: str) -> None:
        color[node] = gray
        path.append(node)
        for neighbor in adjacency.get(node, ()):
            if color.get(neighbor, white) == gray:
                # Back-edge: extract cycle from the stack.
                try:
                    start = path.index(neighbor)
                except ValueError:
                    continue
                cycle = tuple(path[start:])
                found.add(_normalize_cycle(cycle))
            elif color.get(neighbor, white) == white:
                dfs(neighbor)
        path.pop()
        color[node] = black

    for node in sorted(adjacency):
        if color[node] == white:
            dfs(node)

    return tuple(sorted(found))


# ─────────────────────────────────────────────────────────────────────
# Mapper
# ─────────────────────────────────────────────────────────────────────

class DependencyMapper:
    """Build a :class:`DependencyGraph` from ``FileAnalysis`` records."""

    def build(self, analyses: list[FileAnalysis]) -> DependencyGraph:
        """Return the dependency graph of the analyzed files."""
        if not analyses:
            return DependencyGraph(nodes=(), edges=(), cycles=())

        index = self._build_index(analyses)
        nodes, edges = self._collect_edges(analyses, index)
        cycles = self._detect_cycles_from_edges(nodes, edges)

        return DependencyGraph(
            nodes=tuple(sorted(nodes)),
            edges=tuple(sorted(edges)),
            cycles=cycles,
        )

    # ------------------------------------------------------------------
    # Internal steps
    # ------------------------------------------------------------------

    @staticmethod
    def _build_index(analyses: list[FileAnalysis]) -> dict[str, str]:
        """Module → path index (first writer wins, stdlib excluded)."""
        index: dict[str, str] = {}
        for analysis in analyses:
            for key in _module_keys(analysis.path):
                if key in _STDLIB_MODULES:
                    continue
                index.setdefault(key, analysis.path)
        return index

    @classmethod
    def _collect_edges(
        cls,
        analyses: list[FileAnalysis],
        index: dict[str, str],
    ) -> tuple[set[str], set[tuple[str, str]]]:
        """Build the node set and the edge set."""
        nodes: set[str] = {a.path for a in analyses}
        edges: set[tuple[str, str]] = set()

        for analysis in analyses:
            source = analysis.path
            for imp in analysis.imports:
                targets = cls._resolve(
                    imp.module, imp.names, imp.level, index,
                )
                for target in targets:
                    if target != source:
                        edges.add((source, target))

        return nodes, edges

    @staticmethod
    def _detect_cycles_from_edges(
        nodes: set[str],
        edges: set[tuple[str, str]],
    ) -> tuple[tuple[str, ...], ...]:
        """Build adjacency from edges and detect cycles."""
        adjacency: dict[str, list[str]] = {node: [] for node in nodes}
        for src, dst in edges:
            adjacency[src].append(dst)
        return _detect_cycles(adjacency)

    @staticmethod
    def _resolve(
        module: str,
        names: tuple[str, ...],
        level: int,
        index: dict[str, str],
    ) -> list[str]:
        """Return target paths for a single import.

        - ``import foo`` or ``import foo.bar`` → lookup ``module``.
        - ``from foo import bar`` → lookup ``foo.bar``, then ``bar``.
        - Relative imports (``level > 0``) are ignored in v1: their
          ``module`` field holds the *relative* name, not an absolute
          one, so any naive lookup would be a false positive.
        """
        if level > 0:
            # Relative import (``from . import x``, ``from ..mod import y``).
            # Ignored in v1 — see ``docs/INDEXER.md`` §8.
            return []

        if not module:
            return []

        resolved: list[str] = []
        if module in index:
            resolved.append(index[module])

        for name in names:
            full = f"{module}.{name}" if module else name
            if full in index:
                resolved.append(index[full])
            # No fallback on bare ``name``: `from X import main` must
            # not match an unrelated `main.py`. This was the source of
            # many false-positive edges and cycles.

        # Deduplicate preserving order.
        seen: set[str] = set()
        unique: list[str] = []
        for p in resolved:
            if p not in seen:
                seen.add(p)
                unique.append(p)
        return unique


__all__ = ["DependencyMapper", "DependencyGraph"]
