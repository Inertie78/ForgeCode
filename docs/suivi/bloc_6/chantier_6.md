# Bloc 6 — Chantier 6 : HybridRanker RRF

**Statut** : à démarrer (après chantier 5)
**Durée estimée** : 3h
**Dépendances** : chantiers 3, 4, 5

---

## Objectif

Combiner plusieurs rankers via Reciprocal Rank Fusion (RRF) ou
fusion pondérée.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Fusion par défaut : RRF (`k = 60`) |
| 2 | Alternative : weighted sum avec `alpha` paramétrable |
| 3 | RRF robuste au passage à l'échelle (pas de normalisation) |
| 4 | Liste des rankers internes fournie à la construction |
| 5 | Fichier absent d'un ranker contribue 0 pour ce ranker |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/context/ranking/hybrid.py`**

Contenu :

- `HybridConfig` : dataclass avec
  - `fusion: Literal["rrf", "weighted"] = "rrf"`
  - `rrf_k: int = 60`
  - `alpha: float = 0.5` (pour weighted)
- `HybridRanker` : implémente `FileRanker`
  - prend une liste de `FileRanker` internes
  - RRF : `score(d) = somme 1 / (k + rank_i(d))`
  - weighted : `score(d) = somme alpha_i * score_i(d)` (normalisé)
  - tri décroissant

**`src/forgecode/core/context/ranking/factory.py`**

Contenu :

- `build_ranker(config: RankingConfig) -> FileRanker`
  - `lexical` : `LexicalRanker`
  - `bm25` : `BM25Ranker`
  - `sbert` : `SBERTRanker`
  - `hybrid` : `HybridRanker` avec `[lexical, bm25]` par défaut

**`tests/core/test_context_ranking_hybrid.py`**
**`tests/core/test_context_ranking_factory.py`**

Tests :

- RRF fusionne correctement deux classements
- weighted respecte `alpha`
- fichier absent d'un ranker : score réduit
- factory retourne le bon ranker par stratégie
- factory respecte `RankingConfig`

### Fichiers à modifier

**`src/forgecode/core/context/ranking/__init__.py`**

- exporter `HybridRanker`, `HybridConfig`, `build_ranker`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/context/ranking/base.py`
2. `src/forgecode/core/context/ranking/lexical.py`
3. `src/forgecode/core/context/ranking/bm25.py`
4. `src/forgecode/core/context/ranking/sbert.py`
5. `src/forgecode/core/config.py`

---

## Commit cible

```
feat(context): add HybridRanker (RRF) + ranker factory
```

---

## Critères de validation

- [ ] `ranking/hybrid.py` + `ranking/factory.py` créés
- [ ] RRF et weighted implémentés
- [ ] Factory respecte `RankingConfig`
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
