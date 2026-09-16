# ⚛️ ForgeCode — Templates ReAct

Ce dossier contient **tous les prompts utilisés par le moteur ReAct** de ForgeCode.  
Ils sont chargés via le moteur de templates unifié (`TemplateEngine`) et utilisés par :

- `ReActLoop`
- `ReactTemplateEngine`
- les agents ReAct (CodingAgent, PlannerAgent, ReviewerAgent)

L’architecture est conçue pour être **modulaire**, **extensible**, et **agent‑aware**.

---

# 🧭 Structure générale

```
prompts/react/
│
├── react_loop.md          → Fichier principal contenant les blocs [REACT_*]
├── REACT_SYSTEM_PROMPT.md → Prompt système ReAct
├── REACT_STEP_START.md    → Log début d’étape
├── REACT_THOUGHT_LOG.md   → Log Thought/Action
├── REACT_MAX_STEPS.md     → Message max steps
│
└── agents/                → Prompts ReAct spécifiques aux agents
    ├── coding/system.md
    ├── planner/system.md
    └── reviewer/system.md
```

---

# 🟦 1. Fichier principal : `react_loop.md`

Ce fichier contient des **blocs `[KEY]`** utilisés par ReActLoop.

Exemples de blocs :

- `[REACT_SYSTEM_PROMPT]`
- `[REACT_STEP_START]`
- `[REACT_THOUGHT_LOG]`
- `[REACT_MAX_STEPS]`

Ces blocs peuvent être surchargés par des fichiers individuels `.md` portant le même nom.

---

# 🟩 2. Templates ReAct globaux

| Fichier | Rôle |
|---------|------|
| `REACT_SYSTEM_PROMPT.md` | Prompt système ReAct |
| `REACT_STEP_START.md` | Log début d’étape |
| `REACT_THOUGHT_LOG.md` | Log Thought/Action |
| `REACT_MAX_STEPS.md` | Trop d’étapes |

### Variables disponibles

- `{{AGENT}}` → nom de l’agent ReAct  
- `{{STEP}}` → numéro d’étape  
- `{{THOUGHT}}`  
- `{{ACTION}}`  

---

# 🟪 3. Templates ReAct Agents (`prompts/react/agents/`)

Chaque agent ReAct peut avoir son propre prompt système.

```
prompts/react/agents/
│
├── coding/system.md
├── planner/system.md
└── reviewer/system.md
```

Chargement via :

```
ReactTemplateEngine.agent_tpl(agent_name, "system")
```

### Agents supportés

| Agent | Fichier | Rôle |
|-------|---------|------|
| CodingAgent | `coding/system.md` | Rédaction et édition de code |
| PlannerAgent | `planner/system.md` | Génération de plans |
| ReviewerAgent | `reviewer/system.md` | Review de code |

---

# 🧩 4. Résumé

Le dossier `prompts/react/` fournit :

- les prompts du moteur ReAct  
- les prompts système des agents ReAct  
- les blocs `[REACT_*]` utilisés par ReActLoop  
- une architecture propre, extensible et template‑driven  

Ce dossier est essentiel pour le fonctionnement du pipeline ReAct de ForgeCode.
