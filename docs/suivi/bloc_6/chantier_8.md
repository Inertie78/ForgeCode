# Bloc 6 — Chantier 8 : Documentation CONTEXT.md

**Statut** : à démarrer (après chantier 7)
**Durée estimée** : 3h30
**Dépendances** : chantiers 1 à 7

---

## Objectif

Produire `docs/CONTEXT.md`, la documentation de référence du
Context Engine, et un `docs/suivi/bloc_6/journal.md` propre.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Un seul fichier `docs/CONTEXT.md` (pas de doc éclatée) |
| 2 | Public cible : contributeurs et utilisateurs avancés |
| 3 | Inclut : architecture, contrats, exemples, limites |
| 4 | Inclut un tableau des stratégies de ranking |

---

## Livrables

### Fichiers à créer

**`docs/CONTEXT.md`**

Sections :

1. Vue d'ensemble
2. Pipeline scan → score → read → build
3. `ContextManager` : rôle et API
4. `ContextBuilder` : budget, manifest, invariants
5. `TokenBudget` et `TokenEstimator` : calibration
6. Summarizer hybride (chantier 1)
7. Ranking multi-stratégies :
   - Protocol `FileRanker`
   - `LexicalRanker`
   - `BM25Ranker`
   - `SBERTRanker`
   - `HybridRanker` (RRF)
   - `build_ranker` factory
8. Configuration (`RankingConfig`, `SummarizerConfig`)
9. Exemples d'usage
10. Limites et pistes futures

**`docs/suivi/bloc_6/journal.md`**

Contenu :

- Chronologie des chantiers
- Décisions prises en cours de route
- Blocages rencontrés et résolution
- Métriques (temps passé, LOC ajoutées)

### Fichiers à modifier

**`docs/ROADMAP.md`**

- Passer le bloc 6 en `terminé`
- Cocher la ligne dans le tableau d'état

**`docs/suivi/bloc_6/README.md`**

- Passer le bloc en `terminé`
- Résumé des 8 chantiers livrés

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/context/__init__.py`
2. `src/forgecode/core/context/context_builder.py`
3. `src/forgecode/core/context/context_manager.py`
4. `src/forgecode/core/context/tokenizer.py`
5. `src/forgecode/core/context/summarizer.py`
6. `src/forgecode/core/context/ranking/__init__.py`
7. `src/forgecode/core/context/ranking/factory.py`
8. `src/forgecode/core/config.py`

---

## Commit cible

```
docs(context): add CONTEXT.md and close bloc 6
```

---

## Critères de validation

- [ ] `docs/CONTEXT.md` complet et à jour
- [ ] `docs/suivi/bloc_6/journal.md` complet
- [ ] `docs/ROADMAP.md` mis à jour
- [ ] `docs/suivi/bloc_6/README.md` mis à jour
- [ ] Tous les chantiers 1–7 validés
- [ ] Pre-commit 7/7

---

## Journal

(vide)
