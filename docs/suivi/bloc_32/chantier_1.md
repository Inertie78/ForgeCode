# Bloc 32 — Chantier 1 : `EvaluationResult` + `SemanticEvaluator`

**Statut** : ✅ terminé (commit `2ced5d6`)
**Durée estimée** : 20h
**Dépendances** : bloc 31

---

## Objectif

Créer l'évaluateur sémantique qui vérifie que le code produit satisfait
l'objectif initial.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `EvaluationResult` frozen |
| 2 | `evaluate()` prend l'objectif, le diff, et le résultat des tests |
| 3 | Second LLM avec prompt adversarial |
| 4 | Exécution d'exemples concrets si l'objectif en contient |
| 5 | `confidence` : 0.0 à 1.0 |
| 6 | Tests avec LLM mocké |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/planning/evaluation.py`**

- `EvaluationResult` : dataclass frozen
- `EvaluationError(ForgeCodeError)` : exception

**`src/forgecode/core/planning/semantic_evaluator.py`**

- `SemanticEvaluator.__init__(llm, prompt_manager)`
- `SemanticEvaluator.evaluate(objective, diff, tests_passed) -> EvaluationResult`
- `_extract_examples(objective) -> list[str]` : extrait les exemples concrets
- `_run_examples(examples) -> list[str]` : exécute les exemples
- `_build_evaluation_prompt(...) -> str`

**`src/forgecode/prompts/planning/SEMANTIC_EVALUATE.md`**

Prompt template :

- `{{OBJECTIVE}}` : objectif initial
- `{{DIFF}}` : diff produit
- `{{TESTS_PASSED}}` : bool
- `{{EXAMPLES}}` : exemples exécutés
- `{{SCHEMA}}` : schéma JSON attendu

**`tests/core/planning/test_evaluation.py`**

Tests :

- `EvaluationResult` créé valide
- `evaluate()` avec objectif simple + tests verts → `satisfied=True`
- `evaluate()` avec objectif complexe + tests rouges → `satisfied=False`
- `evaluate()` avec exemples concrets → exemples exécutés
- `evaluate()` avec LLM incertain → `confidence` basse
- `evaluate()` avec réponse LLM invalide → `EvaluationError`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/planning/plan.py` (bloc 31)
2. `src/forgecode/prompts/__init__.py`
3. `src/forgecode/llm/__init__.py`
4. Un exemple de prompt dans `src/forgecode/prompts/react/agents/reviewer/system.md`

---

## Commit cible

```
feat(planning): add EvaluationResult and SemanticEvaluator
```

---

## Critères de validation

- [ ] `evaluation.py` créé
- [ ] `semantic_evaluator.py` créé
- [ ] Prompt `SEMANTIC_EVALUATE.md` créé
- [ ] `evaluate()` fonctionne avec LLM mocké
- [ ] Exemples concrets exécutés
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
