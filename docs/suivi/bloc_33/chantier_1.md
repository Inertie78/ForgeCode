# Bloc 33 — Chantier 1 : `PlanRecord` + `ProceduralMemory`

**Statut** : à démarrer
**Durée estimée** : 15h
**Dépendances** : bloc 7, bloc 31

---

## Objectif

Créer la mémoire procédurale : stockage et recherche de plans réussis.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `PlanRecord` frozen |
| 2 | Collection ChromaDB `procedural_plans` |
| 3 | Recherche par similarité SBERT |
| 4 | Mémorise succès ET échecs |
| 5 | `project_fingerprint` : hash du projet |
| 6 | Tests avec ChromaDB mocké |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/memory/plan_record.py`**

- `PlanRecord` : dataclass frozen
- `PlanRecordError(ForgeCodeError)` : exception

**`src/forgecode/core/memory/procedural.py`**

- `ProceduralMemory.__init__(store)`
- `ProceduralMemory.remember(record) -> None`
- `ProceduralMemory.recall(objective, k=3) -> list[PlanRecord]`
- `ProceduralMemory.forget(record_id) -> None`
- `_compute_fingerprint(workspace) -> str`
- `_serialize(record) -> dict`, `_deserialize(dict) -> PlanRecord`

**`tests/core/memory/test_plan_record.py`**

Tests :

- `PlanRecord` créé valide
- Sérialisation/désérialisation round-trip
- `project_fingerprint` cohérent

**`tests/core/memory/test_procedural.py`**

Tests avec ChromaDB mocké :

- `remember()` stocke un record
- `recall()` retrouve un plan similaire
- `recall()` retourne les k plus proches
- `recall()` avec objectif inconnu → liste vide
- `forget()` supprime un record
- Les échecs sont aussi mémorisés

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/memory/` (bloc 7, API `VectorStore`)
2. `src/forgecode/core/planning/plan.py` (bloc 31)
3. `src/forgecode/core/embedding.py` (bloc 7)

---

## Commit cible

```
feat(memory): add PlanRecord and ProceduralMemory
```

---

## Critères de validation

- [ ] `plan_record.py` créé
- [ ] `procedural.py` créé
- [ ] `remember()` / `recall()` fonctionnent
- [ ] Collection ChromaDB dédiée
- [ ] Tests passent (ChromaDB mocké)
- [ ] Pre-commit 7/7

---

## Journal

(vide)
