# Bloc 6 — Chantier 3 : LexicalRanker

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 3h
**Dépendances** : chantier 2

---

## Objectif

Wrapper `FileScorer` (implémentation lexicale existante) derrière
l'interface `FileRanker`.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `LexicalRanker` délègue à `FileScorer`, aucun scoring réimplémenté |
| 2 | La stratégie `lexical` reste le défaut rétrocompatible |
| 3 | Le score rendu est strictement identique à celui de `FileScorer` |
| 4 | Tri décroissant appliqué en sortie |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/context/ranking/lexical.py`**

Contenu :

- `LexicalRanker` : implémente `FileRanker`
  - détient une instance `FileScorer`
  - `rank(files, root, query)` appelle `FileScorer.score`
    et retourne la liste triée décroissante
  - filtre les scores ≤ 0

**`tests/core/test_context_ranking_lexical.py`**

Tests :

- `LexicalRanker` retourne les mêmes scores que `FileScorer`
- ordre décroissant respecté
- fichier sans match exclu
- query vide : comportement stable

### Fichiers à modifier

**`src/forgecode/core/context/ranking/__init__.py`**

- exporter `LexicalRanker`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/context/file_scorer.py`
2. `src/forgecode/core/context/ranking/base.py`
3. `src/forgecode/core/context/ranking/__init__.py`
4. `tests/core/test_file_scorer.py`

---

## Commit cible

```
feat(context): add LexicalRanker wrapping FileScorer
```

---

## Critères de validation

- [ ] `ranking/lexical.py` créé
- [ ] Parité stricte avec `FileScorer`
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
