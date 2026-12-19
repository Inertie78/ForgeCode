# core/repo_map/graph.py

"""Graphe Repo Map — fusion des edges imports + calls.

Le graphe combine deux signaux :

- **imports** (``kind="import"``) : signal primaire, fiable, depuis
  ``DependencyMapper``. C'est ce signal qui alimente le PageRank.
- **calls** (``kind="call"``) : signal secondaire, depuis
  ``CallExtractor``. Sert de **départage** (et plus tard, au tri
  local des symboles).

Résolution des ``CallRef`` (naïve, assumée) :

- On construit un index ``{callee_name → set(fichiers)}`` sur les
  symboles du projet (fonctions et méthodes).
- Un ``CallRef`` produit un edge ``call`` si et seulement si
  ``callee_name`` correspond à **exactement un** fichier du projet
  (pas d'ambiguïté). Les homonymes sont ignorés (pas de faux positif).
- Les appels à des symboles définis dans le **même** fichier ne
  produisent pas d'edge (self-loop évité).
- Les noms builtins sont déjà exclus en amont par ``CallExtractor``.

Le graphe ne calcule **pas** le PageRank — c'est le rôle de
``pagerank.py`` (étape 3+). Il expose juste une structure exploitable.
"""

from __future__ import annotations

from dataclasses import dataclass

from forgecode.core.indexer import DependencyGraph, FileAnalysis, FunctionInfo
from forgecode.core.logger import LoggerManager
from forgecode.core.repo_map.call_extractor import CallExtractor
from forgecode.core.repo_map.models import RepoMapEdge, SymbolNode

logger = LoggerManager.get_logger(__name__)


@dataclass(frozen=True)
class RepoMapGraph:
    """Graphe Repo Map — vue immuable du projet.

    Attributes:
        nodes: Tuple trié de chemins de fichiers (nœuds du graphe).
        edges: Tuple trié d'arêtes ``(source, target, kind)``.
        symbols_by_file: Dict ``{chemin → tuple[SymbolNode, ...]}``
            (symboles par fichier, ordre source préservé).
        cycles: Cycles d'imports (depuis ``DependencyGraph``),
            tuple de tuples de chemins (normalisés comme l'existant).
    """

    nodes: tuple[str, ...]
    edges: tuple[RepoMapEdge, ...]
    symbols_by_file: dict[str, tuple[SymbolNode, ...]]
    cycles: tuple[tuple[str, ...], ...]

    def import_edges(self) -> tuple[tuple[str, str], ...]:
        """Retourne les edges d'import sous forme de paires."""
        return tuple(
            (e.source, e.target)
            for e in self.edges
            if e.kind == "import"
        )


# ─────────────────────────────────────────────────────────────────────
# Extraction des symboles
# ─────────────────────────────────────────────────────────────────────

def _extract_symbols_from_analysis(
    analysis: FileAnalysis,
) -> tuple[SymbolNode, ...]:
    """Convertit un ``FileAnalysis`` en ``SymbolNode``s.

    Mapping :

    - ``FunctionInfo`` → ``SymbolNode(kind="function")``
    - ``ClassInfo`` → ``SymbolNode(kind="class")``
    - ``ClassInfo.methods`` → ``SymbolNode(kind="method")``
      avec nom qualifié ``"Cls.method"``.
    """
    symbols: list[SymbolNode] = []

    for fn in analysis.functions:
        symbols.append(
            SymbolNode(
                file=analysis.path,
                name=fn.name,
                kind="function",
                lineno=fn.lineno,
                signature=_format_function_signature(fn),
            )
        )

    for cls in analysis.classes:
        symbols.append(
            SymbolNode(
                file=analysis.path,
                name=cls.name,
                kind="class",
                lineno=cls.lineno,
                signature=f"class {cls.name}",
            )
        )
        for method in cls.methods:
            symbols.append(
                SymbolNode(
                    file=analysis.path,
                    name=f"{cls.name}.{method.name}",
                    kind="method",
                    lineno=method.lineno,
                    signature=_format_function_signature(method),
                )
            )

    # Tri par lineno (ordre source).
    symbols.sort(key=lambda s: s.lineno)
    return tuple(symbols)


def _format_function_signature(fn: FunctionInfo) -> str:
    """Rend une signature ``def name(args) -> returns``."""
    args = ", ".join(fn.args)
    if fn.returns:
        return f"def {fn.name}({args}) -> {fn.returns}"
    return f"def {fn.name}({args})"


# ─────────────────────────────────────────────────────────────────────
# Construction des edges call
# ─────────────────────────────────────────────────────────────────────

def _build_symbol_index(
    symbols_by_file: dict[str, tuple[SymbolNode, ...]],
) -> dict[str, set[str]]:
    """Index ``{nom_simple → {fichiers}}``.

    Le nom simple est le dernier segment : ``"Cls.method"`` → ``"method"``.
    Fonctions et classes top-level gardent leur nom tel quel.
    """
    index: dict[str, set[str]] = {}
    for file_path, symbols in symbols_by_file.items():
        for sym in symbols:
            simple_name = sym.name.rsplit(".", 1)[-1]
            index.setdefault(simple_name, set()).add(file_path)
    return index


def _call_edges(
    symbols_by_file: dict[str, tuple[SymbolNode, ...]],
) -> set[RepoMapEdge]:
    """Produit les edges ``call`` à partir des fichiers analysés.

    Pour chaque fichier, on extrait les ``CallRef`` via
    ``CallExtractor``, et on résout chaque ``callee_name`` contre
    l'index des symboles :

    - nom unique → un edge ``call`` (si fichier différent du caller).
    - nom ambigu (plusieurs fichiers) → ignoré.
    - nom inconnu → ignoré.
    """
    index = _build_symbol_index(symbols_by_file)
    extractor = CallExtractor()
    edges: set[RepoMapEdge] = set()

    for file_path in symbols_by_file:
        try:
            with open(file_path, "r", encoding="utf-8") as fh:
                source = fh.read()
        except OSError:
            continue

        calls = extractor.extract(source, file_path)
        for call in calls:
            targets = index.get(call.callee_name, set())
            if len(targets) != 1:
                continue  # 0 = inconnu, >1 = ambigu
            target = next(iter(targets))
            if target != call.caller_file:
                edges.add(
                    RepoMapEdge(
                        source=call.caller_file,
                        target=target,
                        kind="call",
                    )
                )
    return edges


# ─────────────────────────────────────────────────────────────────────
# Builder
# ─────────────────────────────────────────────────────────────────────

def build_repo_map_graph(
    analyses: list[FileAnalysis],
    dep_graph: DependencyGraph,
) -> RepoMapGraph:
    """Construit le graphe Repo Map.

    Args:
        analyses: Analyses AST des fichiers Python (typiquement issues
            de ``ProjectAnalyzer.analyze_files``).
        dep_graph: Graphe d'imports (depuis ``DependencyMapper``).
            Fournit les edges ``import`` et les ``cycles``.

    Returns:
        Un ``RepoMapGraph`` immuable.
    """
    # 1. Symboles par fichier.
    symbols_by_file: dict[str, tuple[SymbolNode, ...]] = {
        a.path: _extract_symbols_from_analysis(a) for a in analyses
    }

    # 2. Edges import depuis le DependencyGraph.
    edges: set[RepoMapEdge] = {
        RepoMapEdge(source=src, target=dst, kind="import")
        for src, dst in dep_graph.edges
    }

    # 3. Edges call (résolution naïve).
    edges |= _call_edges(symbols_by_file)

    # 4. Nœuds = union des fichiers analysés + nœuds du dep_graph.
    #    (dep_graph.nodes peut contenir des fichiers sans analyse AST
    #    — non, en fait, mais on garantit l'union par sécurité.)
    nodes = tuple(
        sorted({a.path for a in analyses} | set(dep_graph.nodes))
    )

    return RepoMapGraph(
        nodes=nodes,
        edges=tuple(sorted(edges, key=lambda e: (e.source, e.target, e.kind))),
        symbols_by_file=symbols_by_file,
        cycles=dep_graph.cycles,
    )


__all__ = ["RepoMapGraph", "build_repo_map_graph"]
