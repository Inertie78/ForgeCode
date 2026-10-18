# Bloc 7 — Chantier 5 : Refactor SBERTRanker → SentenceEmbedder

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 45 min
**Dépendances** : chantier 1 (`SentenceEmbedder`)

---

## Objectif

Fermer la dette de duplication introduite par le bloc 6 : `SBERTRanker`
implémente sa propre logique de lazy loading, `cache_folder`,
`local_files_only`, et factory de modèle. `SentenceEmbedder` (chantier
1) fait exactement la même chose. Deux sources de vérité pour le même
concept = bug garanti à la prochaine évolution.

**Pourquoi ce chantier est dans le bloc 7 et pas reporté** : si on
reporte, on laisse deux implémentations divergentes pendant N blocs.
Un bug fix dans l'une ne sera pas dans l'autre. Le coût est 45 min
maintenant, 2h dans 6 mois quand on aura oublié pourquoi les deux
divergent.

---

## Décisions actées

| # | Décision |
|---|----------|
| D-REF-1 | `SBERTRanker` instancie un `SentenceEmbedder` en interne, et `rank()` appelle `self._embedder.embed([...])`. |
| D-REF-2 | API publique de `SBERTRanker` **inchangée** : `model_name`, `cache_folder`, `local_files_only`, `model_factory` restent des paramètres de constructeur. Les transmettre à `SentenceEmbedder`. |
| D-REF-3 | Suppression du `_cached_default_model_factory` local (remplacé par le cache interne de `SentenceEmbedder`). |
| D-REF-4 | Aucun changement de comportement observable : les 2906 tests passent **sans modification**. |
| D-REF-5 | Le scoring (cosinus sur summaries) reste dans `SBERTRanker`. `SentenceEmbedder` ne fait qu'encoder. |

---

## Livrables

### Fichiers modifiés

- **`src/forgecode/core/context/ranking/sbert.py`**
  - `__init__` : instancie `SentenceEmbedder` avec les mêmes params
  - `rank()` : utilise `self._embedder.embed(texts)` au lieu de
    `self._model.encode(texts)`
  - suppression de `_cached_default_model_factory` et du lazy loading
    local

### Fichiers créés

- **Aucun.** Les tests existants de `SBERTRanker` couvrent le refactor.

### Fichiers à ne pas toucher

- **`tests/context/ranking/test_sbert.py`** — doivent passer tels quels.
  Si un test casse, c'est que le refactor a changé le comportement.

---

## Critères de validation

- [ ] `SBERTRanker` utilise `SentenceEmbedder` en interne
- [ ] API publique inchangée (params de constructeur identiques)
- [ ] `_cached_default_model_factory` local supprimé
- [ ] 2906 tests passent **sans modification de tests**
- [ ] Bench `make context-rank-sbert` donne les mêmes scores
- [ ] Pre-commit 8/8

---

## Commit

```
refactor(context): SBERTRanker uses SentenceEmbedder (no behavior change)
```

---

## Journal

À remplir : décisions D-REF-1 à 5, diff LOC, vérification bench.
