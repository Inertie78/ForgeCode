# Bloc 6 — Chantier 4 : BM25Ranker

**Statut** : à démarrer (après chantier 3)
**Durée estimée** : 3h
**Dépendances** : chantier 2

---

## Objectif

Ajouter une stratégie de ranking BM25 (Okapi BM25) basée sur
`rank_bm25`. Plus robuste que le scoring lexical naïf sur des
requêtes longues.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Dépendance `rank-bm25` ajoutée en extra `[ranking]` |
| 2 | Paramètres `k1 = 1.5`, `b = 0.75` par défaut, configurables |
| 3 | Tokenization : split simple sur whitespace + lowercase |
| 4 | Pas de stemming (complexité inutile pour un premier jet) |
| 5 | Le ranker lit les fichiers via `ContextFileReader` (pas d'I/O directe) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/context/ranking/bm25.py`**

Contenu :

- `BM25Config` : dataclass avec `k1: float = 1.5`, `b: float = 0.75`
- `BM25Ranker` : implémente `FileRanker`
  - construit l'index BM25 à la volée (par appel)
  - retourne la liste triée décroissante
  - fallback : si aucun fichier ne contient un terme de la query,
    retourne une liste vide (pas de crash)

**`tests/core/test_context_ranking_bm25.py`**

Tests :

- BM25 retourne des scores > 0 pour des fichiers contenant la query
- fichier sans match exclu
- paramètres `k1`/`b` configurables
- dépendance absente : `ImportError` explicite
- robustesse sur query vide

### Fichiers à modifier

**`src/forgecode/core/context/ranking/__init__.py`**

- exporter `BM25Ranker`, `BM25Config`

**`pyproject.toml`**

- ajouter extra `[ranking]` avec `rank-bm25`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/context/ranking/base.py`
2. `src/forgecode/core/context/file_reader.py`
3. `pyproject.toml`

---

## Commit cible

```
feat(context): add BM25Ranker with rank-bm25
```

---

## Critères de validation

- [ ] `ranking/bm25.py` créé
- [ ] Extra `[ranking]` dans `pyproject.toml`
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
