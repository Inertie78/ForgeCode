# Bloc 33 — Chantier 2 : `PlanRecord` + `ProceduralMemory`

**Statut** : ✅ terminé
**Durée réelle** : — (estimation 15h)
**Dépendances** : bloc 7, bloc 31

---

## Objectif

Créer la mémoire procédurale : stockage et recherche de plans exécutés
(succès ET échecs, D4).

**Objectif atteint** : `PlanRecord` + `ProceduralMemory` branchés dans
`forgecode/memory/` (note : chemin réel `memory/`, pas `core/memory/`,
cf. D28-ter), collection ChromaDB dédiée `procedural_plans`, tests
via fake `client_factory` (D36).

---

## Livrables

### Fichiers créés

- `src/forgecode/memory/plan_record.py` — `PlanRecord` frozen,
  `serialize_plan_record`, `deserialize_plan_record`, `now_utc_iso`
- `src/forgecode/memory/procedural.py` — `ProceduralMemory` (remember,
  recall, forget, get, count, stats), `compute_fingerprint`
- `tests/memory/test_plan_record.py` — 9 tests
- `tests/memory/test_procedural.py` — 17 tests

### Fichiers modifiés

- `src/forgecode/core/planning/plan.py` — `plan_to_dict` JSON-compatible
  (`_step_to_dict`), correction D30-bis. **Vrai bug du bloc 31 corrigé.**
- `tests/core/planning/test_plan.py` — `test_plan_to_dict_is_json_compatible`
  (test de non-régression D30-bis)

---

## Décisions actées (mises à jour)

| # | Décision | Réf. |
|---|----------|------|
| 1 | `PlanRecord` frozen | acté |
| 2 | Collection ChromaDB `procedural_plans` | acté |
| 3 | Recherche par similarité SBERT | acté |
| 4 | Mémorise succès ET échecs | acté |
| 5 | `project_fingerprint` : hash du **contenu** des `*.py` | **D32-v2** |
| 6 | Tests avec fake `client_factory` (pas de mock ChromaDB) | **D36** |

Voir `journal.md` pour D30-D44 (15 décisions) et D28-bis/ter/quater,
D30-bis, D32-v2, L9-L15, L11-bis.

---

## Commit cible

feat(memory): add PlanRecord and ProceduralMemory (D30-D44)
- plan_record.py : trace immuable d'un plan exécuté
- procedural.py : persistance + rappel par similarité SBERT
- Correctif plan.py : plan_to_dict JSON-compatible (D30-bis)
- 35 tests, round-trip garanti


---

## Critères de validation

- [x] `plan_record.py` créé
- [x] `procedural.py` créé
- [x] `remember()` / `recall()` fonctionnent
- [x] Collection ChromaDB dédiée
- [x] Tests passent (fake `client_factory`, D36)
- [x] Pre-commit 7/7
- [x] `pyright` 0 erreur
- [x] `pytest -q` → 3339 passed
- [x] **Bonus** : bug `plan_to_dict` du bloc 31 corrigé (D30-bis)
