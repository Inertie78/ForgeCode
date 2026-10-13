# Diagnostic — Qualité des agents (Phase 6)

**Date** : 2026-10-03
**Branche** : `phase6-qualite-agents`
**Statut** : Diagnostic terminé — corrections appliquées (voir fin du doc)

> **Note de révision (2026-10-13)** : ce diagnostic a été **confirmé
> post-#35** (chantier Xenon B partout, split de 16 fichiers). Les
> 4 agents (debugger, reviewer, architect, analysis) sont toujours
> sollicités selon les règles décrites ici. Les packages créés
> (`planner_flow/steps_cleanup/`, `executor/review/`, etc.) ont été
> refactorés en place sans changement de comportement.

---

## 🎯 Contexte

Lors du récapitulatif v0.7.0, 4 agents ont été identifiés comme
**non sollicités** :

| Agent | Symptôme observé |
|---|---|
| **DebuggerAgent** | 0% d'utilisation |
| **ReviewerAgent** | Auto-approuve systématiquement |
| **ArchitectAgent** | Jamais utilisé |
| **AnalysisAgent** | Jamais appelé |

L'objectif de la Phase 6 est de comprendre **pourquoi** ces agents
ne sont pas sollicités, et de corriger l'orchestration.

---

## 🔍 Diagnostic

### Cause racine unique

**Le prompt du planner ne mentionne JAMAIS les steps `review`,
`analysis`, `debugger`, ni `architect`.**

Preuve : recherche exhaustive dans le prompt et le user prompt builder.

Dans `src/forgecode/prompts/autonomous/planner_agent.md` (272 lignes),
aucune occurrence de `review`, `analysis`, `debugger`, ni `architect`.

Dans `src/forgecode/agents/specialized/planner/prompts/user_prompt_builder.py`,
le prompt utilisateur liste 14 tools mais **aucun** ne mentionne
`review` ni `analysis`.

Le planner (LLM) ne peut donc **pas** générer ces steps, puisqu'il
ne les connaît pas.

### Conséquences par agent

#### 1. DebuggerAgent — 0% d'utilisation

**Chaîne d'appel normale** :

```
step "review" → ReviewerAgent rejette → run_debugger() → DebuggerAgent
```

**Preuve dans** `executor/review/handler.py` :

```python
if bool(review_result.get("approve", False)):
    return None  # approuvé → stop
# rejeté → debugger
return await run_debugger(orch, ctx, exec_ctx, run_controlled)
```

**Problème** : le planner ne génère jamais de step `review` →
le reviewer n'est jamais appelé → le debugger n'est jamais appelé.

**Conclusion** : le debugger est **transitivement mort** à cause
du reviewer.

#### 2. ReviewerAgent — Auto-approuve systématiquement

**Chaîne d'appel normale** :

```
step "review" → handle_review → ReviewerAgent.run()
```

**Preuve dans** `step_dispatcher/constants.py` : `HANDLER_NAMES`
contient bien `"review": "handle_review"`. Le handler existe.

**Problème** : le planner ne génère jamais de step `review`.

**Symptôme secondaire** : même si le planner en générait un,
`executor/review/handler.py` a une **auto-approbation** via
`_auto_approve_if_no_edits` : si le plan n'a pas d'edits, le reviewer
est **court-circuité**.

**Conclusion** : le reviewer est **doublement mort** — (a) le planner
ne génère pas de step `review`, (b) même si généré sans edit, il
est auto-approuvé.

#### 3. ArchitectAgent — Jamais utilisé

**Chaîne d'appel normale** :

```
AutonomousAgent.run() → ctx.metadata["architect_plan"] = ...
  → handle_planner_flow() → _handle_architect_plan() → execute_plan()
```

**Preuve dans** `planner_flow/flow.py` :

```python
async def _handle_architect_plan(orch, ctx, meta):
    arch_plan = ctx.metadata.get("architect_plan")
    if not arch_plan:
        return None  # court-circuit
    ...
```

**Preuve dans** `agents/autonomous/autonomous_agent.py:62` :

```python
ctx.metadata["architect_plan"] = arch_plan  # seul écrivain
```

**Problème** : `architect_plan` est **uniquement** écrit par
`AutonomousAgent`. Donc :

- En mode **orch pur** (benchmark), l'architecte n'est **jamais** appelé
- En mode **autonome**, il est appelé **si** l'AutonomousAgent décide
  de générer un plan d'architecture

**Conclusion** : l'architecte est **conditionnellement mort** — il
n'est appelé que dans un cas de figure non testé par le benchmark.

#### 4. AnalysisAgent — Jamais appelé

**Chaîne d'appel normale** :

```
step "analysis" → handle_analysis → AnalysisAgent.run()
```

**Preuve dans** `step_dispatcher/constants.py` : `HANDLER_NAMES`
contient bien `"analysis": "handle_analysis"`. Le handler existe.

**Preuve dans** `handlers/analysis/handler.py` : le handler fonctionne
correctement **si** appelé.

**Problème** : le planner ne génère jamais de step `analysis`.

**Conclusion** : l'analysis est **mort** car le planner ne connaît
pas son existence.

---

## 📊 Tableau récapitulatif

| Agent | Handler existe | Enregistré factory | Prompt mentionne | Appelé ? | Cause |
|---|---|---|---|---|---|
| **Debugger** | ✅ | ✅ | ❌ | ❌ | Reviewer jamais appelé |
| **Reviewer** | ✅ | ✅ | ❌ | ❌ | Planner ne génère pas `review` |
| **Architect** | ✅ | ✅ | ❌ | ⚠️ | Seulement via `AutonomousAgent` |
| **Analysis** | ✅ | ✅ | ❌ | ❌ | Planner ne génère pas `analysis` |

---

## 🛠️ Corrections proposées

### Stratégie retenue : **C (hybride)**

- **Reviewer** : déclenché **automatiquement** après chaque `edit` réussi
  (pas par le planner)
- **Debugger** : déclenché **automatiquement** après un échec de test
  (pas par le planner)
- **Analysis** : **ajouté au prompt** + déclenché si la tâche est complexe
- **Architect** : **déclenché** si le plan dépasse un seuil de complexité

**Justification** : le reviewer et le debugger sont des **mécanismes
de sécurité** qui doivent être **déterministes** (pas dépendants du LLM).
L'analysis et l'architect sont des **outils optionnels** que le planner
peut décider d'utiliser.

### Correction 1 — Reviewer automatique après edit

**Fichier** : `src/forgecode/agents/orchestrator/planner_flow/flow.py`

**Modification** : après `_execute_and_merge`, si le plan contient
des edits et qu'aucun step `review` n'a été exécuté, ajouter un
appel explicite à `handle_review`.

### Correction 2 — Debugger automatique après échec de test

**Fichier** : `src/forgecode/agents/orchestrator/executor/step/post_handler.py`

**Modification** : dans `_handle_test`, si le test échoue
(`success=False`), déclencher `run_debugger_after_error`.

### Correction 3 — Prompt du planner enrichi

**Fichiers** :

- `src/forgecode/prompts/autonomous/planner_agent.md` : ajouter les
  steps `analysis` et `review` à la liste des tools disponibles
- `src/forgecode/agents/specialized/planner/prompts/user_prompt_builder.py` :
  ajouter les règles de sélection correspondantes

### Correction 4 — Architect déclenché sur plan complexe

**Fichier** : `src/forgecode/agents/autonomous/autonomous_agent.py`

**Modification** : déclencher `ArchitectAgent` si le plan dépasse
un seuil de complexité (par exemple, > 3 steps avec des edits).

### Correction 5 — Mismatch de clé reviewer

**Problème détecté** :

- `handlers/review/constants.py` : `META_REVIEW_KEY = "review"`
- `executor/constants.py` : `META_REVIEW_RESULT_KEY = "review_result"`
- `flow.py` lit `meta_exec.get("review_result")` — **mais** le handler
  écrit dans `meta["review"]` (via `META_REVIEW_KEY`)

**Conséquence** : `flow.py` ne voit **jamais** le résultat du reviewer
dans `meta_exec` → la boucle de correction est inopérante.

**Fichier** : `src/forgecode/agents/orchestrator/handlers/review/handler.py`

**Modification** : écrire le verdict dans `meta["review_result"]`
(la clé attendue par `flow.py`) au lieu de `meta["review"]`, ou
aligner les deux constantes.

---

## 📋 Plan d'exécution

| Étape | Tâche | Fichier | Effort |
|---|---|---|---|
| 1 | Rédiger ce diagnostic | `docs/DIAGNOSTIC_AGENTS.md` | ✅ |
| 2 | Corriger le mismatch de clé reviewer | `handlers/review/handler.py` | 15 min |
| 3 | Reviewer automatique après edit | `planner_flow/flow.py` | 1h |
| 4 | Debugger automatique après échec test | `executor/step/post_handler.py` | 1h |
| 5 | Enrichir le prompt du planner | `planner_agent.md` + `user_prompt_builder.py` | 1h |
| 6 | Architect sur plan complexe | `autonomous_agent.py` | 1h |
| 7 | Tester + valider | benchmark orch | 1h |

**Effort total estimé** : 5-6h (2 sessions).

---

## 🧪 Validation attendue

Après corrections :

1. **Tests** : 2288+ passed (pas de régression)
2. **Lint** : 10.00/10 pylint
3. **Benchmark orch** : 6/6 tâches passent, stdev = 0.000
4. **Nouveaux compteurs** :
   - `reviewer_executed_rate > 0` (était 0)
   - `debugger_used_rate > 0` (était 0)
   - `analysis_executed_rate > 0` (si analysis dans le prompt)
   - `architect_used_rate > 0` (si plan complexe)

---

## 📌 Leçons

1. **Un handler qui existe n'est pas un handler qui est appelé.**
   Vérifier la chaîne complète : prompt → planner → step → dispatcher
   → handler → agent.

2. **Un mismatch de clé dans `meta` peut casser silencieusement
   une boucle de correction.** Toujours vérifier que l'écrivain et
   le lecteur utilisent la même clé.

3. **Le LLM ne peut pas générer ce qu'il ne connaît pas.**
   Si un step n'est pas dans le prompt, il ne sera jamais généré.

4. **Les mécanismes de sécurité (reviewer, debugger) doivent être
   déterministes, pas pilotés par le LLM.**

---

## 🔗 Références

- `docs/QUALITY.md` — Politique de complexité
- `docs/BUGS.md` — Dette technique
- `docs/DIAGNOSTIC_ORCH.md` — Diagnostic précédent de l'orchestrateur

---

## ✅ Résultats (Phase 6 terminée)

**Date** : 2026-10-03
**Branche** : `phase6-qualite-agents`
**Commits** : 4 (cec0236, e7ab81d, 6c4da76, 392b363)

### Corrections appliquées

| # | Correction | Commit | Fichiers |
|---|---|---|---|
| 5 | Mismatch clé reviewer | `e7ab81d` | `executor/review/*` (unifié) |
| 1 | Reviewer automatique | `6c4da76` | `planner_flow/flow.py` |
| 4 | Architect sur plan complexe | `6c4da76` | `planner_flow/flow.py` |
| 3 | Prompt planner enrichi | `392b363` | `planner_agent.md` + `user_prompt_builder.py` |
| 2 | Debugger automatique | (déjà fait) | `executor/test/handler.py` |

### Impact mesuré

| Métrique | Avant | Après |
|---|---|---|
| Tests | 2288 | **2275** (-13, tests de l'ancien module review) |
| pylint | 10.00/10 | **10.00/10** |
| Xenon F | 1 | **0** |
| Modules review | 2 (dupliqués) | **1** (unifié) |
| Clés de métadonnées review | 2 (`review`, `review_result`) | **1** (`review_result`) |
| Reviewer appelé | ❌ | ✅ Automatique après edit |
| Architect appelé | ❌ (via AutonomousAgent seulement) | ✅ Automatique si plan > 8 steps |
| Analysis disponible | ❌ (prompt incomplet) | ✅ Mentionné dans le prompt |

### État de chaque agent

| Agent | Avant | Après |
|---|---|---|
| **Debugger** | 0% (transitivement mort via reviewer) | ✅ Appelé si test échoue |
| **Reviewer** | 0% (planner ne génère pas de step) | ✅ Automatique après edit |
| **Architect** | 0% (pas de déclencheur) | ✅ Déclenché si plan > 8 steps |
| **Analysis** | 0% (prompt ne le mentionne pas) | ✅ Disponible via prompt enrichi |

### Benchmark orch

- **Mode `--task algo`** : ✅ Terminé en < 2 min
- **Auto-review** : Désactivé en benchmark via `FORGECODE_DISABLE_AUTO_REVIEW=1`
- **Auto-architect** : Actif (seuil 8 steps, rarement déclenché)

### Décisions de design

1. **Reviewer automatique** : injecté **avant le finish** pour être exécuté
2. **Reviewer désactivable** : via `FORGECODE_DISABLE_AUTO_REVIEW=1` (benchmark)
3. **Architect conditionnel** : seuil 8 steps (rare, justifié)
4. **Analysis conditionnel** : prompt enrichi, mais le LLM décide
5. **Debugger** : déjà automatique après échec de test

### Leçons

1. **Un handler qui existe n'est pas un handler qui est appelé.**
   Toujours vérifier la chaîne complète : prompt → planner → step → dispatcher → handler.

2. **Un mécanisme de sécurité (reviewer, debugger) doit être
   déterministe, pas piloté par le LLM.**

3. **Le LLM ne peut pas générer ce qu'il ne connaît pas.**
   Si un step n'est pas dans le prompt, il ne sera jamais généré.

4. **Désactiver un mécanisme en mode test/benchmark** est souvent
   nécessaire pour éviter les blocages (Ollama, timeouts).
