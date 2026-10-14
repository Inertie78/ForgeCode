# Bloc 6 — Chantier 7 : Intégration ContextManager + migration

**Statut** : à démarrer (après chantier 6)
**Durée estimée** : 4h30
**Dépendances** : chantier 6

---

## Objectif

Brancher le nouveau système de ranking dans `ContextManager`.
Déprécier `FileScorer` sans le supprimer (rétrocompatibilité).

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `ContextManager` accepte un `RankingConfig` optionnel |
| 2 | Défaut : `strategy="lexical"` (rétrocompat strict) |
| 3 | `FileScorer` reste en place, marqué déprécié en docstring |
| 4 | Les tests existants passent SANS modification |
| 5 | `RankingConfig` ajouté dans `core/config.py` |

---

## Livrables

### Fichiers à modifier

**`src/forgecode/core/config.py`**

Ajouter :

- `RankingConfig` : dataclass avec les champs décidés
  (`strategy`, `bm25_k1`, `bm25_b`, `sbert_model`,
  `hybrid_fusion`, `hybrid_alpha`)
- Intégration dans `Settings` via un champ `ranking: RankingConfig`
- Valeurs par défaut rétrocompatibles (`strategy="lexical"`)

**`src/forgecode/core/context/context_manager.py`**

- `ContextManager.__init__` : accepte
  `ranking_config: RankingConfig | None = None`
- Si `ranking_config is None` : comportement actuel (utilise `FileScorer`)
- Sinon : construit un `FileRanker` via `build_ranker`
  et l'utilise pour le scoring
- `_build_scored_context` : appelle le ranker au lieu de `FileScorer`

**`src/forgecode/core/context/file_scorer.py`**

- Ajouter un marquage déprécié dans la docstring
- Ne pas casser l'API existante

### Fichiers à créer

**`tests/core/test_context_manager_ranking.py`**

Tests :

- `ContextManager` avec `RankingConfig(strategy="lexical")` :
  comportement identique à l'existant
- `ContextManager` avec `RankingConfig(strategy="bm25")` : utilise BM25
- `ContextManager` sans `ranking_config` : comportement rétrocompat

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/config.py`
2. `src/forgecode/core/context/context_manager.py`
3. `src/forgecode/core/context/file_scorer.py`
4. `src/forgecode/core/context/ranking/factory.py`
5. `tests/unit/test_context_manager.py`
6. `tests/core/test_file_scorer.py`

---

## Commit cible

```
feat(context): wire ranking strategies into ContextManager
```

---

## Critères de validation

- [ ] `RankingConfig` dans `core/config.py`
- [ ] `ContextManager` accepte la config
- [ ] `FileScorer` marqué déprécié
- [ ] Tests existants passent sans modif
- [ ] Nouveaux tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
