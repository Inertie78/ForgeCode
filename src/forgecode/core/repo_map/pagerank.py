# core/repo_map/pagerank.py

"""PageRank maison (power iteration) pour la Repo Map.

Algorithme classique (Page & Brin, 1998) :

    PR(n) = (1 - d) / N + d * Σ_{m ∈ in(n)} PR(m) / outdeg(m)

où ``d`` est le damping factor (0.85 par défaut), ``N`` le nombre de
nœuds, et ``in(n)`` les prédécesseurs de ``n``.

Choix de design :

- **Zéro dépendance** (pas de networkx) : power iteration en ~30 lignes,
  testable, déterministe.
- **Nœuds sans arête** : reçoivent le score uniforme ``(1-d)/N`` +
  redistribution du dangling mass (les nœuds sans successeur
  redistribuent leur score à tous les nœuds — évite la perte de masse).
- **Tie-break déterministe** : la sortie est triée par (score desc,
  nom asc), comme les ``FileRanker`` existants.
- **Convergence** : ``max_iter=100``, ``tol=1e-6`` sur la norme L1.
  Si non convergé, on log un warning et on retourne le dernier état.
"""

from __future__ import annotations

from typing import Sequence

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# Défauts (alignés sur la littérature : Page et al. 1998, NetworkX).
_DEFAULT_DAMPING: float = 0.85
_DEFAULT_MAX_ITER: int = 100
_DEFAULT_TOL: float = 1e-6


def _build_out_adjacency(
    nodes: Sequence[str],
    edges: Sequence[tuple[str, str]],
) -> tuple[dict[str, list[str]], dict[str, int]]:
    """Construit l'adjacence sortante et l'out-degree.

    Les edges pointant vers des nœuds inconnus sont ignorés (défensif :
    le graphe est censé être cohérent, mais on ne crashe pas).
    """
    node_set = set(nodes)
    adj: dict[str, list[str]] = {n: [] for n in nodes}
    outdeg: dict[str, int] = {n: 0 for n in nodes}
    for src, dst in edges:
        if src in node_set and dst in node_set and src != dst:
            adj[src].append(dst)
            outdeg[src] += 1
    return adj, outdeg


def _dangling_nodes(nodes: Sequence[str], outdeg: dict[str, int]) -> list[str]:
    """Retourne les nœuds sans successeur (dangling nodes)."""
    return [n for n in nodes if outdeg[n] == 0]


def _iteration(
    nodes: Sequence[str],
    adj: dict[str, list[str]],
    outdeg: dict[str, int],
    scores: dict[str, float],
    damping: float,
) -> dict[str, float]:
    """Une itération de power iteration.

    Retourne le nouveau vecteur de scores (non normalisé — la
    normalisation est faite par l'appelant via ``scores`` dont la
    somme vaut 1).
    """
    n = len(nodes)
    if n == 0:
        return {}

    base = (1.0 - damping) / n
    new_scores: dict[str, float] = {node: base for node in nodes}

    # Contribution des nœuds avec successeurs.
    dangling_mass = 0.0
    for src in nodes:
        if outdeg[src] == 0:
            dangling_mass += scores[src]
            continue
        share = damping * scores[src] / outdeg[src]
        for dst in adj[src]:
            new_scores[dst] += share

    # Redistribution de la masse des dangling nodes (uniformément).
    if dangling_mass > 0.0:
        extra = damping * dangling_mass / n
        for node in nodes:
            new_scores[node] += extra

    return new_scores


def _l1_diff(a: dict[str, float], b: dict[str, float]) -> float:
    """Norme L1 de la différence entre deux vecteurs."""
    return sum(abs(a[k] - b[k]) for k in a)


def pagerank(
    nodes: Sequence[str],
    edges: Sequence[tuple[str, str]],
    *,
    damping: float = _DEFAULT_DAMPING,
    max_iter: int = _DEFAULT_MAX_ITER,
    tol: float = _DEFAULT_TOL,
) -> tuple[tuple[str, float], ...]:
    """Calcule le PageRank des nœuds.

    Args:
        nodes: Noms des nœuds (chemins de fichiers).
        edges: Paires ``(source, cible)``. Auto-boucles et edges vers
            des nœuds inconnus ignorés.
        damping: Damping factor ``d`` (défaut 0.85).
        max_iter: Nombre maximal d'itérations (défaut 100).
        tol: Tolérance de convergence L1 (défaut 1e-6).

    Returns:
        Tuple de ``(node, score)`` trié par (score desc, node asc),
        somme des scores = 1.0. Vide si ``nodes`` est vide.

    Example:
        >>> pagerank(["a", "b"], [("a", "b")])
        (('b', 0.65), ('a', 0.35))
    """
    unique_nodes = tuple(dict.fromkeys(nodes))
    n = len(unique_nodes)
    if n == 0:
        return ()

    adj, outdeg = _build_out_adjacency(unique_nodes, edges)

    # Initialisation uniforme.
    scores: dict[str, float] = {node: 1.0 / n for node in unique_nodes}

    for _ in range(max_iter):
        new_scores = _iteration(unique_nodes, adj, outdeg, scores, damping)
        diff = _l1_diff(scores, new_scores)
        scores = new_scores
        if diff < tol:
            break
    else:
        logger.warning(
            "pagerank: did not converge in %d iterations (diff=%.2e)",
            max_iter,
            _l1_diff(scores, new_scores),
        )

    # Tri déterministe : score desc, node asc.
    ordered = sorted(
        scores.items(),
        key=lambda kv: (-kv[1], kv[0]),
    )
    return tuple(ordered)


__all__ = ["pagerank"]
