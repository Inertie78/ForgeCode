# core/repo_map/budget.py

"""Budget tokens + sélection des symboles pour la Repo Map.

Étant donné un ``RepoMapGraph`` (fichiers + symboles + arêtes) et des
scores PageRank, sélectionne les fichiers/symboles qui tiennent dans
un budget de tokens.

Algorithme :

1. Trier les fichiers par PageRank desc (tie-break : path asc).
2. Pour chaque fichier, estimer le coût en tokens de son rendu
   (header + symboles). Si ça tient dans le budget restant → inclure.
   Sinon → drop (tracked).
3. Retourner un ``RepoMap`` frozen avec manifeste complet.

Invariants (comme ``ContextBundle``) :

- ``files_included ∩ files_dropped = ∅``
- ``files_included ∪ files_dropped = files_total``
- ``tokens_used <= tokens_budget``
"""

from __future__ import annotations

from dataclasses import dataclass

from forgecode.core.context.tokenizer import (
    TokenBudget,
    TokenEstimator,
    get_default_estimator,
)
from forgecode.core.logger import LoggerManager
from forgecode.core.repo_map.graph import RepoMapGraph
from forgecode.core.repo_map.models import SymbolNode

logger = LoggerManager.get_logger(__name__)


# Budget par défaut (aligné sur ContextManager effectif).
DEFAULT_BUDGET_TOKENS: int = 2000

# Longueur max d'une signature dans le rendu.
MAX_SIGNATURE_LEN: int = 80


@dataclass(frozen=True)
class RepoMap:
    """Vue finale de la Repo Map, prête à être rendue.

    Attributes:
        root: Racine du projet (chemin fourni par l'appelant).
        tokens_budget: Budget demandé.
        tokens_used: Tokens effectivement utilisés.
        files_total: Nombre total de fichiers dans le graphe.
        files_included: Fichiers inclus (tuple trié).
        files_dropped: Fichiers droppés (tuple trié).
        symbols: Symboles inclus (tuple, ordre : fichier par
            PageRank desc, puis lineno asc dans le fichier).
        pagerank_scores: Scores PageRank (tuple trié, format
            ``((path, score), ...)`` — déterministe).
        cycles: Cycles d'imports (depuis ``DependencyGraph``).
    """

    root: str
    tokens_budget: int
    tokens_used: int
    files_total: int
    files_included: tuple[str, ...]
    files_dropped: tuple[str, ...]
    symbols: tuple[SymbolNode, ...]
    pagerank_scores: tuple[tuple[str, float], ...]
    cycles: tuple[tuple[str, ...], ...]

    def score_of(self, path: str) -> float:
        """Retourne le score PageRank d'un fichier (0.0 si absent)."""
        for p, s in self.pagerank_scores:
            if p == path:
                return s
        return 0.0


# ─────────────────────────────────────────────────────────────────────
# Estimation par fichier
# ─────────────────────────────────────────────────────────────────────

def _truncate_signature(sig: str, limit: int = MAX_SIGNATURE_LEN) -> str:
    """Tronque une signature à ``limit`` caractères avec ``...``."""
    if len(sig) <= limit:
        return sig
    return sig[: limit - 3] + "..."


def _render_symbol_block(
    symbols: tuple[SymbolNode, ...],
    score: float,
) -> str:
    """Rend un bloc fichier (header + symboles) — utilisé pour
    l'estimation tokens.

    Le rendu exact est dans ``renderer.py`` ; ici on rend une version
    minimale pour estimer le coût, sans dépendre du renderer (évite
    une dépendance circulaire).
    """
    first_file = symbols[0].file
    lines = [f"{first_file}  [{score:.3f}]"]
    for sym in symbols:
        indent = "    " if sym.kind == "method" else "  "
        sig = _truncate_signature(sym.signature)
        suffix = "  # internal" if sym.name.rsplit(".", 1)[-1].startswith("_") else ""
        lines.append(f"{indent}{sig}{suffix}")
    return "\n".join(lines)


def _estimate_file_cost(
    symbols: tuple[SymbolNode, ...],
    score: float,
    estimator: TokenEstimator,
) -> int:
    """Estime le coût tokens d'un fichier (header + symboles)."""
    if not symbols:
        return 0
    return estimator.estimate(_render_symbol_block(symbols, score))


# ─────────────────────────────────────────────────────────────────────
# Sélection
# ─────────────────────────────────────────────────────────────────────

def _select_in_budget(
    ordered: list[tuple[str, float]],
    graph: RepoMapGraph,
    est: TokenEstimator,
    budget: TokenBudget,
) -> tuple[list[str], list[str], list[SymbolNode], int]:
    """Boucle de sélection : parcourt ``ordered`` et remplit le budget.

    Retourne ``(included, dropped, symbols, used)``.
    """
    included: list[str] = []
    dropped: list[str] = []
    symbols_out: list[SymbolNode] = []
    used = 0

    for path, score in ordered:
        file_symbols = graph.symbols_by_file.get(path, ())
        if not file_symbols:
            dropped.append(path)
            continue

        cost = _estimate_file_cost(file_symbols, score, est)
        if budget.fits(cost, used):
            included.append(path)
            symbols_out.extend(file_symbols)
            used += cost
        else:
            dropped.append(path)

    return included, dropped, symbols_out, used


def _complete_ordering(
    graph: RepoMapGraph,
    pagerank_scores: tuple[tuple[str, float], ...],
) -> list[tuple[str, float]]:
    """Complète l'ordre PageRank avec les nœuds manquants (défensif)."""
    seen = {path for path, _ in pagerank_scores}
    ordered = list(pagerank_scores)
    for node in graph.nodes:
        if node not in seen:
            ordered.append((node, 0.0))
    return ordered


def _sort_symbols_by_inclusion(
    symbols: list[SymbolNode],
    included: list[str],
) -> tuple[SymbolNode, ...]:
    """Trie les symboles : ordre d'inclusion, puis lineno asc."""
    included_order = {path: i for i, path in enumerate(included)}
    fallback = len(included)
    return tuple(
        sorted(
            symbols,
            key=lambda s: (included_order.get(s.file, fallback), s.lineno),
        )
    )


def select_symbols(
    root: str,
    graph: RepoMapGraph,
    pagerank_scores: tuple[tuple[str, float], ...],
    *,
    budget_tokens: int = DEFAULT_BUDGET_TOKENS,
    estimator: TokenEstimator | None = None,
) -> RepoMap:
    """Sélectionne fichiers/symboles selon le budget.

    Args:
        root: Racine du projet.
        graph: Graphe Repo Map (fichiers + symboles + edges).
        pagerank_scores: Scores PageRank triés (déjà par score desc).
        budget_tokens: Budget en tokens.
        estimator: Estimateur de tokens (défaut : ``get_default_estimator``).

    Returns:
        Un ``RepoMap`` frozen avec le manifeste complet.
    """
    est = estimator or get_default_estimator()
    budget = TokenBudget(max_tokens=budget_tokens)

    ordered = _complete_ordering(graph, pagerank_scores)
    included, dropped, symbols_out, used = _select_in_budget(
        ordered, graph, est, budget
    )
    symbols_sorted = _sort_symbols_by_inclusion(symbols_out, included)

    repo_map = RepoMap(
        root=root,
        tokens_budget=budget.effective,
        tokens_used=used,
        files_total=len(graph.nodes),
        files_included=tuple(included),
        files_dropped=tuple(dropped),
        symbols=symbols_sorted,
        pagerank_scores=tuple(sorted(ordered)),
        cycles=graph.cycles,
    )

    logger.debug(
        "RepoMap: %d/%d files included, %d/%d tokens, %d symbols",
        len(included),
        len(graph.nodes),
        used,
        budget.effective,
        len(symbols_sorted),
    )
    return repo_map


__all__ = [
    "RepoMap",
    "select_symbols",
    "DEFAULT_BUDGET_TOKENS",
    "MAX_SIGNATURE_LEN",
]
