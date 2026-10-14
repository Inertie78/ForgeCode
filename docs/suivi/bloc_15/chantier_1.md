# Bloc 15 — Chantier 1 : E2E scenarios

**Statut** : à démarrer
**Durée estimée** : 4h
**Dépendances** : aucune (démarrage du bloc 15)

---

## Objectif

Étoffer les tests E2E : 5 scénarios end-to-end couvrant les
parcours utilisateur critiques, du CLI jusqu'au workspace réel.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | 5 scénarios prioritaires (pas d'exhaustivité) |
| 2 | Utilisation d'un orchestrateur factice (FakeModelManager) |
| 3 | Chaque scénario valide un invariant observable |
| 4 | Fixtures partagées dans `tests/e2e/conftest.py` |
| 5 | Temps total E2E < 30s (sinon trop lent) |

---

## Scénarios retenus

1. **Écriture simple** : plan write_file → fichier écrit
2. **Rename AST** : plan ast_edit rename → fichier modifié
3. **Échec edit** : plan avec patch cassé → rollback + stop
4. **Reviewer accepte** : plan complet → PATCH ACCEPTED
5. **Reviewer rejette** : plan patché rejeté → rollback

---

## Livrables

### Fichiers à créer

**`tests/e2e/conftest.py`**

Fixtures :

- `e2e_workspace` : tmpdir avec 1-2 fichiers Python
- `e2e_orchestrator` : orchestrateur configuré avec FakeModelManager
- `e2e_fake_manager` : réponses par rôle
- `capture_prompts` : capture les prompts envoyés au LLM

**`tests/e2e/test_scenario_write.py`**

**`tests/e2e/test_scenario_ast_rename.py`**

**`tests/e2e/test_scenario_edit_failure.py`**

**`tests/e2e/test_scenario_reviewer_accept.py`**

**`tests/e2e/test_scenario_reviewer_reject.py`**

Chaque test :

- construit un workspace
- configure l'orchestrateur avec des réponses factices
- exécute via `handle_with_meta`
- vérifie l'état final du workspace + le meta

---

## Fichiers dont j'ai besoin (inputs)

1. `tests/benchmarks/orchestrator/conftest.py`
2. `tests/benchmarks/orchestrator/fake_llm.py`
3. `tests/benchmarks/orchestrator/responses.py`
4. `tests/e2e/test_pipeline_ast.py`
5. `tests/e2e/test_pipeline_rollback.py`
6. `src/forgecode/agents/orchestrator/base.py`

---

## Commit cible

```
test(e2e): add 5 end-to-end scenarios (CLI → workspace)
```

---

## Critères de validation

- [ ] 5 scénarios E2E fonctionnels
- [ ] Temps total < 30s
- [ ] Fixtures partagées
- [ ] Pre-commit 7/7

---

## Journal

(vide)
