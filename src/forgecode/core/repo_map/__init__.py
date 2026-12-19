# core/repo_map/__init__.py

"""Repo Map — vue d'ensemble du projet, pondérée par centralité.

Public API :

- ``SymbolNode``, ``RepoMapEdge``, ``CallRef`` : modèles frozen.
- ``CallExtractor`` : extraction des appels (ast.Call).
- ``RepoMap`` : vue finale avec manifeste.
- ``RepoMapBuilder`` : orchestration complète (scan → AST → graph
  → PageRank → sélection par budget → ``RepoMap``).
- ``render_text``, ``render_json`` : renderers.
"""

from forgecode.core.repo_map.budget import (
    DEFAULT_BUDGET_TOKENS,
    MAX_SIGNATURE_LEN,
    RepoMap,
    select_symbols,
)
from forgecode.core.repo_map.builder import RepoMapBuilder
from forgecode.core.repo_map.call_extractor import CallExtractor
from forgecode.core.repo_map.graph import (
    RepoMapGraph,
    build_repo_map_graph,
)
from forgecode.core.repo_map.models import (
    CallRef,
    RepoMapEdge,
    SymbolNode,
)
from forgecode.core.repo_map.pagerank import pagerank
from forgecode.core.repo_map.renderer import render_json, render_text

__all__ = [
    # Modèles
    "SymbolNode",
    "RepoMapEdge",
    "CallRef",
    # Extraction
    "CallExtractor",
    # Graphe
    "RepoMapGraph",
    "build_repo_map_graph",
    # PageRank
    "pagerank",
    # Budget / RepoMap
    "RepoMap",
    "select_symbols",
    "DEFAULT_BUDGET_TOKENS",
    "MAX_SIGNATURE_LEN",
    # Builder
    "RepoMapBuilder",
    # Renderers
    "render_text",
    "render_json",
]
