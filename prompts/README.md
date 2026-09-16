# 📘 ForgeCode — Architecture complète des prompts

Ce dossier contient **tous les prompts utilisés par ForgeCode**, organisés par rôle fonctionnel.  
Chaque sous‑dossier correspond à un **moteur agentique** ou à un **composant du pipeline**.

ForgeCode utilise un **moteur de templates unifié**, capable de charger :

- des fichiers `.md`
- des blocs `[KEY]` dans un fichier unique
- des templates agents spécialisés
- des templates globaux
- des templates ReAct
- des templates Autonomous

---

# 🧭 Structure générale

```
prompts/
│
├── autonomous/      → Templates du moteur AutonomousLoop
├── global/          → Templates transversaux (Executor, PlannerFlow, guidelines)
├── react/           → Templates du moteur ReAct
│   └── agents/      → Templates ReAct spécifiques aux agents
└── README.md         ← ce fichier
```

---

# 🟦 1. Templates Autonomous (`prompts/autonomous/`)

Ces templates sont utilisés par :

- `AutonomousLoop`
- `autonomous_agent.py`
- `refactor_detector.py`
- `output_builder.py`

Ils définissent **le comportement du moteur autonome**, étape par étape.

## Templates disponibles

| Template | Rôle |
|---------|------|
| `AUTONOMOUS_ITERATION.md` | Message généré à chaque itération |
| `AUTONOMOUS_PATCH_ACCEPTED.md` | Patch accepté |
| `AUTONOMOUS_PATCH_REJECTED.md` | Patch rejeté |
| `AUTONOMOUS_DEBUG_FIX.md` | Le debugger propose un correctif |
| `AUTONOMOUS_ERROR_DETECTED.md` | Une erreur a été détectée |
| `AUTONOMOUS_SUCCESS.md` | Succès final |
| `AUTONOMOUS_MAX_ITERS.md` | Trop d’itérations |

## Exemple de variables utilisées

- `{{I}}` → numéro d’itération  
- `{{MAX_ITERS}}`  
- `{{RESULT}}`  
- `{{ERROR}}`  
- `{{FIX}}`  

---

# 🟩 2. Templates Global (`prompts/global/`)

Ces templates sont utilisés par :

- `executor.py`
- `planner_flow.py`
- la timeline globale
- les logs unifiés

Ils permettent d’avoir une **cohérence totale** dans les messages du pipeline.

## 2.1 Templates EXECUTOR_*

Utilisés par `executor.py`.

| Template | Rôle |
|---------|------|
| `EXECUTOR_START.md` | Début d’exécution du plan |
| `EXECUTOR_STEP.md` | Log d’une étape |
| `EXECUTOR_REVIEW_REJECTED.md` | Review rejetée |
| `EXECUTOR_TEST_FAILED.md` | Tests échoués |
| `EXECUTOR_FINISH.md` | Étape finish |
| `EXECUTOR_COMPLETE.md` | Fin du plan |

### Variables

- `{{COUNT}}` → nombre d’étapes  
- `{{TYPE}}` → type d’étape  
- `{{TOOL}}` → outil utilisé  

---

## 2.2 Templates PLANNER_*

Utilisés par `planner_flow.py`.

| Template | Rôle |
|---------|------|
| `PLANNER_ARCHITECT_DETECTED.md` | Plan d’architecture détecté |
| `PLANNER_GENERATE_PLAN.md` | Génération d’un plan |
| `PLANNER_REVIEW_APPROVED.md` | Review approuvée |
| `PLANNER_REVIEW_REJECTED.md` | Review rejetée |
| `PLANNER_DEBUG_FIX.md` | Debugger propose un fix |
| `PLANNER_MAX_ITERS.md` | Trop d’itérations |

### Variables

- `{{PLAN}}`  
- `{{ITER}}`  

---

# 🟧 3. Templates ReAct (`prompts/react/`)

Ces templates sont utilisés par :

- `ReActLoop`
- `ReactTemplateEngine`
- les agents ReAct (CodingAgent, PlannerAgent, ReviewerAgent)

## Templates disponibles

| Template | Rôle |
|---------|------|
| `react_loop.md` | Fichier principal contenant les blocs `[REACT_*]` |
| `REACT_SYSTEM_PROMPT.md` | Prompt système ReAct |
| `REACT_STEP_START.md` | Log début d’étape |
| `REACT_THOUGHT_LOG.md` | Log Thought/Action |
| `REACT_MAX_STEPS.md` | Trop d’étapes |

### Variables

- `{{AGENT}}`  
- `{{STEP}}`  
- `{{THOUGHT}}`  
- `{{ACTION}}`  

---

# 🟪 4. Templates ReAct Agents (`prompts/react/agents/`)

Ces templates sont **spécifiques à chaque agent ReAct**.

Structure :

```
prompts/react/agents/
│
├── coding/system.md
├── planner/system.md
└── reviewer/system.md
```

Chaque fichier définit le **prompt système** d’un agent ReAct.

## Agents supportés

| Agent | Fichier | Rôle |
|-------|---------|------|
| CodingAgent | `coding/system.md` | Rédaction et édition de code |
| PlannerAgent | `planner/system.md` | Génération de plans |
| ReviewerAgent | `reviewer/system.md` | Review de code |

Ces fichiers sont chargés via :

```
ReactTemplateEngine.agent_tpl(agent_name, "system")
```

---

# 🧩 5. Résumé de l’architecture

```
prompts/
│
├── autonomous/      → moteur autonome (patching, debug, itérations)
│
├── global/          → logs, timeline, executor, planner
│   ├── EXECUTOR_*
│   ├── PLANNER_*
│   └── forgecode_* (guidelines)
│
├── react/           → moteur ReAct
│   ├── REACT_*
│   └── agents/      → prompts système des agents ReAct
│       ├── coding/
│       ├── planner/
│       └── reviewer/
│
└── README.md        ← documentation complète
```

---

# 🎉 ForgeCode dispose maintenant d’une architecture de prompts :

- **claire**
- **scalable**
- **professionnelle**
- **entièrement template‑driven**
- **compatible avec le moteur unifié**

