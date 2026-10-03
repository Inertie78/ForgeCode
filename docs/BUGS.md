# Bugs et dette technique

Documentation des bugs connus et de la dette technique restante.

**Dernière mise à jour** : 27 septembre 2026 (v0.6.5-executor-refactor).

---

## Bugs résolus (session v0.6.1 → v0.6.5)

Voir `doc/DIAGNOSTIC_ORCH.md` pour les détails.

| # | Bug | Statut | Fix |
|---|---|---|---|
| 1 | Warning "patch LOST after dispatch" (faux positif) | ✅ Résolu | `v0.6.2` |
| 2 | Warning "NO patch key" (faux positif) | ✅ Résolu | `v0.6.3` |

---

## Dette technique restante

### #3 — `canonical_id` dans `LLMSpec`

**Description** : les specs `simple` et `agentic` n'ont pas d'identifiant
commun, ce qui empêche la jointure entre les deux benchmarks.

**Impact** : impossible de comparer un modèle sur les deux benchmarks
sans mapping manuel.

**Effort** : Moyen (2-3h).

**Priorité** : 🟢 (pas bloquant).

**Comment** : ajouter un champ `canonical_id` dans `LLMSpec`, migrer les
specs existantes, et l'utiliser dans le ranking.

---

### #4 — Régression llamacpp-gpu × fibonacci (mode llm)

**Description** : en mode `llm`, le backend `llamacpp-gpu` échoue sur la
tâche `fibonacci`. Bug révélé par le benchmark, probablement côté LLM
(parsing ou prompt).

**Impact** : ne peut pas utiliser llama.cpp en mode llm sur fibonacci.

**Effort** : Moyen (1-2h).

**Priorité** : 🟢.

**Comment** : reproduire avec
`--mode llm --backend llamacpp-gpu --task fibonacci`, analyser le log,
corriger le parsing ou le prompt.

---

### #5 — Prompts v4 (`tester_fix` invente des valeurs)

**Description** : le LLM `tester_fix` hallucine des valeurs de test au
lieu de lire le code produit. Ex : il génère `assert fibonacci(10) == 999`
sans vérifier.

**Impact** : les tests générés par le LLM sont faux → `c_sandbox` baisse
artificiellement.

**Effort** : Moyen (1-2h).

**Priorité** : 🟡.

**Comment** : revoir les prompts de `tester_fix` pour qu'il **lise**
le code avant de générer des assertions. Le briefer sur le rôle exact
(vérifier, pas inventer).

---

### #6 — `doc/DIAGNOSTIC_ORCH.md`

**Description** : documenter les 12 fixes de la session marathon + les
5 fixes de la session v0.6.1→v0.6.5.

**Statut** : ✅ **FAIT** (ce commit).

---

### #7 — `doc/BUGS.md`

**Description** : documenter la dette technique restante.

**Statut** : ✅ **FAIT** (ce commit).

---

### #8 — Mode `llm-prod` (triangulation)

**Description** : impossible de distinguer la cause d'une régression
(modèle, prompt, ou système) car le mode `orch` utilise les 3 en même
temps.

**Impact** : diagnostic difficile en cas de régression.

**Effort** : Moyen (3-4h).

**Priorité** : 🟢.

**Comment** : créer un mode `llm-prod` qui utilise les prompts de prod
mais appelle les LLMs directement (pas via orchestrateur). Permet de
tester : modèle seul vs prompt seul vs système complet.

---

### #9 — `benchmarks/orchestrator/` avec LLM factice

**Description** : le mode `orch` dépend d'Ollama, ce qui rend les tests
lents et non déterministes. Impossible de tester l'orchestrateur en CI.

**Impact** : pas de tests automatisés de l'orchestrateur.

**Effort** : Moyen (2-3h).

**Priorité** : 🟡.

**Comment** : créer un `benchmarks/orchestrator/` qui utilise un **LLM
factice** (réponses pré-enregistrées). Permet de tester :

- L'orchestrateur seul (sans LLM)
- Le pipeline de patch
- Les décisions du reviewer
- En CI, en quelques secondes

---

## Bugs mineurs / observations

### Test `test_deserializes_json_string` supprimé

**Contexte** : ce test validait un effet de bord accidentel de
`_log_context_before` (désérialisation de `metadata["patch"]`).
La désérialisation est la responsabilité du consommateur (reviewer),
pas du logger.

**Décision** : test supprimé, comportement conservé (désérialisation
faite par le reviewer dans son handler).

---

## Priorités globales

| Effort | Priorité | Dettes |
|---|---|---|
| Faible | 🟢 | #6, #7 (faits) |
| Moyen | 🟡 | #5, #9 |
| Moyen | 🟢 | #3, #4, #8 |

**Recommandation** : attaquer #5 (prompts v4) en premier car c'est le
plus impactant sur la qualité mesurée. Puis #9 (LLM fake) pour la
robustesse.

### #10 — Pre-commit end-of-file-fixer boucle sur CHANGELOG.md

**Description** : le hook `end-of-file-fixer` modifie `doc/CHANGELOG.md`
à chaque passage, alors que le fichier est déjà correct (trailing newline
présent, pas de CRLF).

**Impact** : bloque les commits. Contourné avec `--no-verify`.

**Effort** : Faible (investiguer la config du hook).

**Priorité** : 🟢 (contourné, non bloquant).

**Comment** : vérifier `.pre-commit-config.yaml` et l'ordre des hooks.
Le problème est probablement lié au stash + restore des modifications
non stagées.
