# ForgeCode — Prompt System

**Version** : 1.0
**Date** : 2026-11-01
**Bloc** : 9 (Vague A)
**Statut** : ✅ terminé

---

## Vue d'ensemble

ForgeCode utilise un système de prompts **template-driven**, externalisé
dans `src/forgecode/prompts/` et rendu par un moteur unifié
(`TemplateEngine`). Depuis le bloc 9, un point d'entrée unique,
`PromptManager`, compose ce moteur avec le chargeur (`PromptLoader`)
et le validateur (`PromptValidator`).

Objectif : un seul import, un seul comportement, quel que soit le
moteur agentique (ReAct, Autonomous, pipeline global).

---

## Structure `prompts/`

Les prompts sont rangés par **moteur agentique**, pas par agent.
Chaque sous-dossier correspond à un pipeline fonctionnel.

```
src/forgecode/prompts/
│
├── autonomous/     → moteur autonome (patching, debug, itérations)
├── global/         → logs transversaux (Executor, PlannerFlow, guidelines)
├── react/          → moteur ReAct
│   └── agents/     → prompts système des agents ReAct
│       ├── coding/system.md
│       ├── planner/system.md
│       └── reviewer/system.md
└── README.md
```

### `autonomous/`

Utilisé par `AutonomousLoop`, `autonomous_agent.py`, `refactor_detector.py`,
`output_builder.py`. Contient les messages d'itération, d'acceptation ou de
rejet de patch, de succès, d'échec.

Variables typiques : `{{I}}`, `{{MAX_ITERS}}`, `{{RESULT}}`, `{{ERROR}}`, `{{FIX}}`.

### `global/`

Utilisé par `executor.py`, `planner_flow.py` et la timeline globale.
Contient les messages `EXECUTOR_*`, `PLANNER_*`, ainsi que les guidelines.

Variables typiques : `{{COUNT}}`, `{{TYPE}}`, `{{TOOL}}`, `{{PLAN}}`, `{{ITER}}`.

### `react/`

Utilisé par `ReActLoop`, `ReactTemplateEngine` et les agents ReAct.
Le fichier principal `react_loop.md` contient des blocs `[REACT_*]` :

```
[REACT_SYSTEM_PROMPT]
...
[REACT_STEP_START]
...
```

Variables typiques : `{{AGENT}}`, `{{STEP}}`, `{{THOUGHT}}`, `{{ACTION}}`.

### `react/agents/`

Prompts système **spécifiques à chaque agent ReAct**
(`coding/system.md`, `planner/system.md`, `reviewer/system.md`).

Chargés via `TemplateEngine.agent(agent_name, "system")` ou
`PromptManager.agent(agent_name, "system")`.

---

## `PromptManager` — point d'entrée

`PromptManager` **compose** trois collaborateurs :

- `PromptLoader` : charge les fichiers markdown (avec cache).
- `TemplateEngine` : rend les templates (`{{VAR}}`), gère le fallback.
- `PromptValidator` : valide la structure (blocs, variables).

Il **n'implémente rien lui-même** — il délègue. Chaque collaborateur
est injectable via le constructeur, ce qui rend le manager testable
en isolation.

### Construction

```python
from forgecode.utils.prompts import PromptManager

# Comportement par défaut : prompts autonomous/
manager = PromptManager()

# Autre dossier de prompts
manager = PromptManager(base_path="chemin/vers/prompts/autonomous")

# Injection explicite (tests, mocks, config custom)
manager = PromptManager(
    base_path="...",
    loader=my_loader,
    template_engine=my_engine,
    validator=my_validator,
)
```

### API publique

| Méthode | Rôle |
|---|---|
| `load(name, required=True)` | Charge un prompt par nom (délégué à `PromptLoader`). |
| `render(name, **variables)` | Rend un template (délégué à `TemplateEngine.render`). |
| `agent(agent_name, key, **variables)` | Rend un template d'agent avec fallback global. |
| `compose(name, ctx, *, tools=None, memory=None)` | Rend un template avec injection des 4 variables runtime. |
| `validate_all()` | Valide tous les `.md` sous `prompts/` (façade `PromptValidator`). |
| `clear_cache()` | Vide le cache du loader. |

### Garanties

- **Rétrocompatibilité** : `PromptLoader`, `TemplateEngine` et
  `PromptValidator` restent utilisables tels quels. `PromptManager`
  est **additif**.
- **Déterminisme** : mêmes entrées → mêmes sorties. Aucun état caché,
  aucune I/O dans `compose`.
- **Testabilité** : injection de tous les collaborateurs au constructeur.

---

## Variables runtime

`compose` injecte **quatre variables standard** :

| Variable | Source | Format |
|---|---|---|
| `{{goal}}` | `ctx.user_input` | `str` brut, `""` si absent |
| `{{context}}` | `ctx.metadata["files"]` si présent, sinon `ctx.workspace_root`, sinon `""` | `"\n".join(...)` |
| `{{tools}}` | paramètre `tools` de `compose` | `"\n".join(...)`, `""` si `None` |
| `{{memory}}` | paramètre `memory` de `compose` | `str` brut, `""` si `None` |

### Règles

- **Toujours `str`, jamais `None`** — un `None` dans un prompt est un
  bug silencieux classique (`{{memory}}` remplacé par `"None"`).
- **Priorité `context`** : `metadata["files"]` (liste de fichiers in-scope)
  l'emporte sur `workspace_root`. La convention `files` suit celle des
  autres systèmes agentiques.
- **`memory` = résumé déjà produit** — `compose` ne fait **aucune I/O**.
  C'est l'appelant (`BaseAgent.memory` ou équivalent) qui construit le
  résumé. Cela garantit le déterminisme et la testabilité.

### Exemple

```python
from forgecode.utils.prompts import PromptManager
from forgecode.agents.core.base_agent import AgentContext

ctx = AgentContext(
    user_input="Corrige le bug dans parser.py",
    history=[],
    workspace_root="/mon/projet",
    metadata={"files": ["parser.py", "tests/test_parser.py"]},
)

manager = PromptManager()
prompt = manager.compose(
    "planner_agent",   # nom du template
    ctx,
    tools=["read_file", "write_file", "run_tests"],
    memory="Résumé : 2 fichiers modifiés, tests partiellement verts",
)

# prompt contient les 4 variables injectées
```

---

## Validation via `PromptValidator`

`PromptManager.validate_all()` est une **façade** sur
`PromptValidator.validate_all()`. Elle parcourt tous les `.md` sous
`prompts/` et retourne `{relative_path: {ok, errors, vars, blocks}}`.

### Usage

```python
report = manager.validate_all()
for path, result in report.items():
    if not result["ok"]:
        print(f"❌ {path}: {result['errors']}")
```

### Limites connues

- **Regex `VAR_PATTERN`** : `\{\{([A-Z0-9_]+)\}\}` — ne matche **pas**
  les variables minuscules (`{{context}}`, `{{goal}}`, etc.). Les
  variables runtime du bloc 9 ne sont donc pas détectées par le
  validateur actuel. **À corriger dans un futur bloc** (élargir la
  regex à `[A-Za-z0-9_]+`).
- **Pas de validation croisée** entre un prompt et le contexte d'appel
  (`compose`) — le validateur vérifie la **structure**, pas la
  **pertinence**.

Ces limites sont acceptées au bloc 9. `PromptValidator` n'a **pas** été
modifié (rétrocompat stricte).

---

## Migration depuis `PromptLoader` / `TemplateEngine`

### `PromptLoader` — déprécié (docstring)

`PromptLoader` **reste fonctionnel**. Il est marqué comme déprécié en
docstring uniquement (`PromptManager` est le point d'entrée recommandé).

| Avant | Après |
|---|---|
| `PromptLoader().load("x.md")` | `PromptManager().load("x.md")` |
| `PromptLoader().clear_cache()` | `PromptManager().clear_cache()` |
| `PromptLoader().reload(...)` | (pas d'équivalent direct, utiliser `clear_cache` puis `load`) |

### `TemplateEngine` — conservé, non déprécié

`TemplateEngine` est **utilisé en interne** par `PromptManager`. Il
reste l'API bas niveau pour les cas où l'on veut uniquement le rendu
(pas de validation, pas de chargement). **Non déprécié.**

### `PromptValidator` — inchangé

Le validateur n'a pas été modifié au bloc 9. Ses limites documentées
ci-dessus sont **reportées**.

---

## Exemples d'usage

### Chargement simple

```python
from forgecode.utils.prompts import PromptManager

manager = PromptManager()
content = manager.load("planner_agent.md")
```

### Rendu avec variables

```python
rendered = manager.render(
    "EXECUTOR_STEP",
    COUNT=3,
    TYPE="edit",
    TOOL="write_file",
)
```

### Template d'agent avec fallback

```python
system = manager.agent("coding", "system")
# → agents/coding/system.md (ou fallback global)
```

### Composition avec `AgentContext`

```python
rendered = manager.compose("planner_agent", ctx, tools=["read_file"], memory="...")
```

### Validation

```python
report = manager.validate_all()
```

### Vidange du cache

```python
manager.clear_cache()
```

---

## Limites et pistes futures

- **Regex `PromptValidator.VAR_PATTERN`** : ne matche pas les variables
  minuscules. Élargir à `[A-Za-z0-9_]+` dans un futur bloc.
- **`TemplateEngine.base_paths` relatifs** : les chemins par défaut
  (`"prompts/react"`, `"prompts/autonomous"`, …) sont **relatifs au CWD**.
  Le manager fonctionne correctement quand le CWD est la racine du repo,
  mais c'est fragile. Piste : rendre les `base_paths` absolus par défaut
  (via `get_prompt_path`). **Non traité au bloc 9** pour ne pas élargir
  le périmètre.
- **W0622 `**vars` dans `TemplateEngine`** : `TemplateEngine.render` et
  `TemplateEngine.agent` réutilisent le nom `vars`, ce qui redéfinit le
  builtin et déclenche `W0622` sous Pylint. **Non traité** (rétrocompat).
  Correctif possible en renommant `**vars` → `**variables` dans
  `engine.py` (chantier séparé).
- **Prompts inline résiduels** : certains prompts sont encore construits
  inline dans les agents (`f-strings`, triple-quotes). Migration
  progressive vers `prompts/` — **piste future** (bloc 10+ ou dédié).
- **Pas de versioning des prompts** : les prompts n'ont pas de numéro
  de version propre. Piste : ajouter un en-tête `Version:` dans chaque
  `.md` et le valider.
- **Pas de test de non-régression sémantique** : les tests vérifient la
  **structure** (variables injectées, blocs présents), pas la **qualité
  sémantique** du prompt (est-ce que le LLM répond mieux avec l'ancien
  ou le nouveau ?). Le bloc 32 (évaluateur sémantique) ouvrira cette
  voie.
