# 🌍 ForgeCode — Templates Globaux

Ce dossier contient **tous les templates transversaux** utilisés par les composants centraux de ForgeCode :

- l’**Executor** (exécution des plans)
- le **PlannerFlow** (génération et correction de plans)
- les **guidelines ForgeCode** (style, sécurité, cohérence)

Ces templates ne sont pas liés à un agent particulier.  
Ils assurent une **cohérence globale** dans les logs, la timeline et les messages système.

---

# 🧭 Structure générale

```
prompts/global/
│
├── EXECUTOR_*.md     → Templates utilisés par executor.py
├── PLANNER_*.md      → Templates utilisés par planner_flow.py
├── forgecode_*.md    → Guidelines internes (non chargées par TemplateEngine)
└── README.md          ← ce fichier
```

---

# 🟦 1. Templates EXECUTOR_*

Ces templates sont utilisés par :

- `agents/orchestrator/executor.py`
- le moteur d’exécution des plans
- la timeline d’exécution

Ils décrivent **chaque étape du pipeline d’exécution**.

| Template | Rôle |
|---------|------|
| `EXECUTOR_START.md` | Début d’exécution du plan |
| `EXECUTOR_STEP.md` | Log d’une étape |
| `EXECUTOR_REVIEW_REJECTED.md` | Review rejetée |
| `EXECUTOR_TEST_FAILED.md` | Tests échoués |
| `EXECUTOR_FINISH.md` | Étape finish |
| `EXECUTOR_COMPLETE.md` | Fin du plan |

### Variables disponibles

- `{{COUNT}}` → nombre d’étapes  
- `{{TYPE}}` → type d’étape  
- `{{TOOL}}` → outil utilisé  

---

# 🟩 2. Templates PLANNER_*

Ces templates sont utilisés par :

- `agents/orchestrator/planner_flow.py`
- la boucle de génération / correction de plan

Ils décrivent **le comportement du PlannerFlow**.

| Template | Rôle |
|---------|------|
| `PLANNER_ARCHITECT_DETECTED.md` | Plan d’architecture détecté |
| `PLANNER_GENERATE_PLAN.md` | Génération d’un plan |
| `PLANNER_REVIEW_APPROVED.md` | Review approuvée |
| `PLANNER_REVIEW_REJECTED.md` | Review rejetée |
| `PLANNER_DEBUG_FIX.md` | Debugger propose un fix |
| `PLANNER_MAX_ITERS.md` | Trop d’itérations |

### Variables disponibles

- `{{PLAN}}`  
- `{{ITER}}`  

---

# 🧩 3. Résumé

Le dossier `prompts/global/` fournit :

- les templates du pipeline global (Executor + PlannerFlow)  
- une architecture claire, modulaire et extensible  

Il constitue la base de la cohérence globale de ForgeCode.
