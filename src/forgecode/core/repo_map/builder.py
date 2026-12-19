# core/repo_map/builder.py

"""RepoMapBuilder — orchestration complète de la Repo Map.

Pipeline (une seule passe sur le filesystem) :

    ProjectScanner → ProjectAnalyzer → DependencyMapper
        → CallExtractor (re-parse) → build_repo_map_graph
        → pagerank → select_symbols → RepoMap

Le builder expose deux points d'entrée :

- ``build()`` : version synchrone (tests, CLI, usage offline).
- ``build_async()`` : version asynchrone (orchestrateur, agents).
  Enveloppe ``build()`` dans ``asyncio.to_thread`` pour ne pas
  bloquer l'event loop.

Choix de design :

- **Une seule passe d'analyse AST** : ``ProjectAnalyzer.analyze_files``
  est appelé une fois, et ses résultats alimentent à la fois le
  ``DependencyMapper`` et le ``RepoMapGraph``.
- **Fail-safe** : toute exception I/O est loggée et la Repo Map
  retournée est vide (``RepoMap`` avec 0 fichiers). Le builder ne
  lève jamais — c'est un contrat pour l'appelant (tool, CLI,
  planner) qui veut une dégradation gracieuse.
- **Budget par défaut** : 2000 tokens (aligné sur ``ContextManager``).
"""

from __future__ import annotations

import asyncio
import dataclasses
import os

from forgecode.core.indexer import (
    DependencyGraph,
    DependencyMapper,
    FileAnalysis,
    ProjectAnalyzer,
    ProjectScanner,
    ScannedFile,
)
from forgecode.core.logger import LoggerManager
from forgecode.core.repo_map.budget import (
    DEFAULT_BUDGET_TOKENS,
    RepoMap,
    select_symbols,
)
from forgecode.core.repo_map.graph import build_repo_map_graph
from forgecode.core.repo_map.pagerank import pagerank

logger = LoggerManager.get_logger(__name__)


class RepoMapBuilder:
    """Construit une Repo Map complète pour un projet.

    Example:
        >>> builder = RepoMapBuilder("/path/to/project")
        >>> repo_map = builder.build()
        >>> len(repo_map.files_included) > 0
        True
    """

    def __init__(
        self,
        root: str,
        *,
        budget_tokens: int = DEFAULT_BUDGET_TOKENS,
    ) -> None:
        self._root = root
        self._budget_tokens = budget_tokens

    def build(self) -> RepoMap:
        """Construit la Repo Map (synchrone).

        Ne lève jamais : en cas d'erreur I/O, retourne une Repo Map
        vide et log un warning.
        """
        try:
            analyses, dep_graph = self._analyze_project()
        except Exception as exc:  # noqa: BLE001 — boundary
            logger.warning(
                "RepoMapBuilder: analysis failed on %s: %s",
                self._root,
                exc,
            )
            return self._empty_repo_map()

        graph = build_repo_map_graph(analyses, dep_graph)
        scores = pagerank(graph.nodes, graph.import_edges())
        return select_symbols(
            self._root,
            graph,
            scores,
            budget_tokens=self._budget_tokens,
        )

    async def build_async(self) -> RepoMap:
        """Version asynchrone (n'exécute pas ``build`` sur l'event loop)."""
        return await asyncio.to_thread(self.build)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _analyze_project(
        self,
    ) -> tuple[list[FileAnalysis], DependencyGraph]:
        """Scan + analyse + graphe de dépendances (une passe)."""
        scanner = ProjectScanner(self._root)
        scanned = scanner.scan()

        analyzer = ProjectAnalyzer()
        absolute_scanned = [
            self._absolutize(s) for s in scanned
        ]
        absolute_analyses = analyzer.analyze_files(absolute_scanned)

        # Les analyses doivent être en chemins relatifs pour le graphe
        # et la Repo Map (contrat : paths root-relative).
        relative_analyses = [
            self._relativize_analysis(a) for a in absolute_analyses
        ]

        dep_graph = DependencyMapper().build(relative_analyses)
        return relative_analyses, dep_graph

    def _absolutize(self, scanned: ScannedFile) -> ScannedFile:
        """Reconstruit un ``ScannedFile`` avec un chemin absolu."""
        return ScannedFile(
            path=os.path.join(self._root, scanned.path),
            extension=scanned.extension,
            size_bytes=scanned.size_bytes,
            language=scanned.language,
        )

    def _relativize_analysis(
        self, analysis: FileAnalysis
    ) -> FileAnalysis:
        """Retourne une copie de ``analysis`` avec un chemin relatif."""
        return dataclasses.replace(
            analysis,
            path=os.path.relpath(analysis.path, self._root),
        )

    def _empty_repo_map(self) -> RepoMap:
        """Retourne une Repo Map vide (fail-safe)."""
        return RepoMap(
            root=self._root,
            tokens_budget=self._budget_tokens,
            tokens_used=0,
            files_total=0,
            files_included=(),
            files_dropped=(),
            symbols=(),
            pagerank_scores=(),
            cycles=(),
        )


__all__ = ["RepoMapBuilder"]
