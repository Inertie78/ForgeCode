# TUI ForgeCode — Guide utilisateur et développeur

> **Version** : 0.9.0 (Phase TUI)
> **Dernière mise à jour** : 2026-12-12

Ce document couvre deux publics :

- **Utilisateurs** : démarrage rapide, interface, slash-commands, modes.
- **Développeurs** : architecture `chat/tui/`, bus d'événements, tests, debug.

---

## Table des matières

1. [Démarrage rapide](#1-démarrage-rapide)
2. [Interface](#2-interface)
3. [Slash-commands](#3-slash-commands)
4. [Modes](#4-modes)
5. [Architecture](#5-architecture)
6. [Bus d'événements](#6-bus-dévénements)
7. [Tests](#7-tests)
8. [Debug](#8-debug)
9. [Limitations connues](#9-limitations-connues)
10. [Roadmap](#10-roadmap)

---

## 1. Démarrage rapide

### Prérequis

- Python ≥ 3.11
- Ollama local (ou un modèle GGUF via `llama-cpp`)
- Un terminal compatible (xterm, tmux, etc.)

### Installation

```bash
# Cloner le repo
git clone git@github.com:Inertie78/ForgeCode.git
cd ForgeCode

# Créer le venv et installer
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Lancer la TUI

```bash
# TUI live (utilise Ollama)
forge

# TUI avec LLM factice (pas besoin d'Ollama)
forge chat --mock-llm

# Headless autonome (sans interface)
forge chat --autonomous -p "objectif"
```

> **Note** : `forge` sans argument lance la TUI. `forge chat` est un alias.
> `forge chat -p "..."` sans `--autonomous` renvoie une erreur (headless ReAct
> non implémenté, voir [Limitations](#9-limitations-connues)).

### Première commande

Une fois dans la TUI, tape :

```
/help
```

Toutes les commandes disponibles s'affichent.

<!--
Screenshot : interface principale
![TUI](./screenshots/tui-main.png)
-->

---

## 2. Interface

### Bannière

Au démarrage, la TUI affiche une bannière avec :

- Le titre et le hint `/help`.
- **Des suggestions contextuelles** basées sur l'état :
  - `/files` (toujours)
  - `/model current` (toujours)
  - `/run <objectif>` (toujours)
  - `/mode react` ou `/mode autonomous` (selon le mode courant)
  - `/memory stats` (si `memory_on` est True)
- L'état courant : mode et budget.

La bannière s'adapte au mode : en `react`, elle suggère de passer en
`autonomous` (et vice-versa).

La TUI se compose de trois zones :

```
┌─────────────────────────────────────────┐
│                                         │
│  Transcript                             │
│  (défilement : messages, événements)    │
│                                         │
├─────────────────────────────────────────┤
│  > _                                    │  Composer
├─────────────────────────────────────────┤
│  Mode: autonomous  Budget: 10  Follow:  │  StatusBar
└─────────────────────────────────────────┘
```

### Transcript

Affiche, dans l'ordre :

- Les messages utilisateur (préfixés `> `)
- Les événements de boucle (`LoopStarted`, `PlanGenerated`, `StepStarted`...)
- Les résultats d'outils (`StepCompleted`, `PatchProposed`)
- Les évaluations (`EvaluationCompleted`)
- Les escalades (`LoopEscalated`)

### Composer

Zone de saisie. Supporte :

- **Texte libre** : envoyé au LLM (mode `react`)
- **Slash-commands** : préfixées par `/`
- **Auto-complétion** : tabulation sur les slash-commands (via `SlashCompleter`)

### StatusBar

Affiche en permanence :

| Champ | Signification |
|---|---|
| `Mode` | `react` / `auto` / `autonomous` |
| `Budget` | Nombre max d'itérations |
| `Follow` | Mode follow (le transcript suit les événements) |

Mise à jour en temps réel via `UIState`.

---

## 3. Slash-commands

| Commande | Effet |
|---|---|
| `/help` | Affiche la liste des commandes |
| `/status` | Affiche l'état (mode, budget, follow) |
| `/mode react\|auto\|autonomous` | Change le mode courant |
| `/budget <n>` | Définit le budget max d'itérations |
| `/run <objective>` | Lance un run dans le mode courant (`react` / `auto` / `autonomous`) |
| `/model list` | Liste les modèles disponibles |
| `/model current` | Affiche le modèle courant |
| `/model use <name>` | Change le modèle courant |
| `/files` | Liste les fichiers du workspace |
| `/memory stats` | Statistiques de la mémoire procédurale |
| `/memory forget <id>` | Oublie un enregistrement |
| `/memory show` | Affiche les enregistrements |
| `/sandbox` | Affiche les permissions du sandbox |
| `/quit` / `/exit` | Quitte la TUI |

### Exemples

```
> /mode autonomous
Mode : autonomous

> /budget 20
Budget : 20

> /model use qwen2.5-coder
Modèle : qwen2.5-coder

> /memory stats
Mémoire procédurale : 12 enregistrements
```

---

## 4. Modes

Trois modes, sélectionnables via `/mode` ou `forge --mode` :

### `react`

Boucle ReAct classique : observation → action → réflexion.

- **Utilisation** : question simple, exploration
- **Budget** : consommé à chaque itération de réflexion
- **Sortie** : réponse textuelle dans le transcript

### `auto`

Planificateur + steps exécutables, sans évaluateur.

- **Utilisation** : tâche structurée sans vérification finale
- **Budget** : consommé à chaque step
- **Sortie** : plan + exécution, sans évaluation

> **Note** : `/run` supporte les 3 modes depuis la v0.9.2.

### `autonomous`

Boucle autonome complète : planner + evaluator + mémoire.

- **Utilisation** : objectif complexe avec vérification
- **Budget** : consommé à chaque itération de la boucle
- **Sortie** : plan, steps, évaluations, mémorisation

C'est le seul mode supporté par `/run` actuellement.

```
> /mode autonomous
Mode : autonomous

> /run "corriger le bug #42"
[LOOP_STARTED] objective=corriger le bug #42, budget=10
[PLAN_GENERATED] iteration=1, steps=3
[STEP_STARTED] step_id=1, tool=read_file
...
```

---

## 5. Architecture

### Arborescence

```
src/forgecode/chat/tui/
├── __init__.py
├── app.py              # ChatTUI + tui_chat() + main()
├── config.py           # resolve_models_config()
├── completion.py       # SlashCompleter
├── mock.py             # FakeLLM + fake_run_loop (--mock-llm)
├── styles.py           # STYLE + helpers wcswidth
├── layout/
│   ├── transcript.py   # TranscriptWindow
│   ├── composer.py     # ComposerWindow
│   └── status_bar.py   # StatusBar + UIState
├── events/
│   ├── consumer.py     # LoopConsumer (10 LoopEventType)
│   └── formatters.py   # render_* (10 formatters)
└── commands/
    ├── dispatch.py     # SlashDispatcher (routage async)
    ├── system.py       # /help, /status, /mode, /budget, /quit
    ├── model_cmds.py   # /model list|current|use
    ├── file_cmds.py    # /files, /run
    ├── memory_cmds.py  # /memory stats|forget|show
    └── sandbox_cmds.py # /sandbox
```

### Modules clés

| Module | Rôle |
|---|---|
| `app.py` | Point d'entrée, `Application` prompt_toolkit, boucle principale |
| `config.py` | Résolution des modèles (Ollama vs GGUF) |
| `completion.py` | Auto-complétion des slash-commands |
| `mock.py` | LLM factice pour tests et `--mock-llm` |
| `layout/` | Fenêtres (transcript, composer, status bar) |
| `events/consumer.py` | Consomme les `LoopEvent` et met à jour l'UI |
| `events/formatters.py` | Rend chaque type d'événement en texte |
| `commands/dispatch.py` | Route les slash-commands vers les handlers |
| `commands/*.py` | Handlers par catégorie |

### Flux d'un run

```
Utilisateur tape /run "objectif"
    ↓
SlashDispatcher.route("/run")
    ↓
handle_run(tui, args)
    ↓
run_autonomous(objective) → AsyncIterator[LoopEvent]
    ↓
LoopConsumer.consume(event)  (pour chaque événement)
    ↓
formatters.render_*(event)
    ↓
TranscriptWindow.append(text)
    ↓
StatusBar.update(UIState)
```

---

## 6. Bus d'événements

### Architecture

Le bus est le point de découplage entre la boucle autonome et l'UI.

```
src/forgecode/
├── core/events/
│   ├── payloads.py        # LoopEventType + 10 dataclasses
│   ├── serialization.py   # to_dict / to_json
│   ├── typed.py           # TOPICS + emit_typed
│   └── __init__.py
└── agents/orchestrator/events/
    ├── bus.py             # AgentEventBus + AgentEvent + EventKind
    └── __init__.py
```

### API

| Méthode | Type | Description |
|---|---|---|
| `bus.publish_nowait(event)` | sync, legacy | Publie un `AgentEvent` |
| `bus.subscribe(kind, handler)` | sync | Souscrit à un `EventKind` ou string |
| `bus.emit_loop(event)` | async, typé | Publie un `LoopEvent` |
| `bus.subscribe_loop(event_type, handler)` | typé | Souscrit à un `LoopEventType` |
| `bus.to_legacy_events()` | compat | Convertit les `LoopEvent` en `AgentEvent` pour l'UI legacy |

### Les 10 types d'événements

| Type | Formatter | Effet UI |
|---|---|---|
| `LOOP_STARTED` | `render_loop_started` | Bannière avec objectif + budget |
| `PLAN_GENERATED` | `render_plan` | Plan + steps numérotés |
| `PLAN_REVISED` | `render_plan_revised` | Plan révisé + raison |
| `STEP_STARTED` | `render_step_started` | Step en cours + outil |
| `STEP_COMPLETED` | `render_step_completed` | Succès/échec + résumé |
| `PATCH_PROPOSED` | `render_patch` | Chemin + diff résumé |
| `EVALUATION_COMPLETED` | `render_evaluation` | Satisfait + confiance |
| `MEMORY_REMEMBERED` | `render_memory` | Enregistrement + objectif |
| `LOOP_ESCALATED` | `render_escalated` | Raison + itérations |
| `LOOP_COMPLETED` | `render_loop_completed` | Résultat final |

### Contrat JSON

`to_dict` / `to_json` produisent un format **public**, verrouillé par
`tests/core/events/test_serialization.py` (19 tests). Toute évolution
du format doit être réfléchie (voir `docs/CHANGELOG.md`).

Exemple :

```python
from forgecode.core.events.payloads import LoopStarted
from forgecode.core.events.serialization import to_json

event = LoopStarted(objective="test", budget=Budget(max_iterations=10))
print(to_json(event))
# {"event_type": "LOOP_STARTED", "objective": "test", "budget": {...}}
```

---

## 7. Tests

### Lancer les tests

```bash
# Suite complète (3426 tests)
make test

# Tests TUI uniquement (39 tests)
pytest tests/chat/tui/ -v

# Tests de sérialisation (19 tests)
pytest tests/core/events/test_serialization.py -v

# Tests CLI
pytest tests/cli/ -v
```

### Structure des tests TUI

```
tests/chat/tui/
├── conftest.py           # Fixtures partagées (fake_tui, fake_bus)
├── _fakes.py             # FakeTUI, FakeBus (mocks)
├── test_app.py           # Tests d'application (create_pipe_input)
├── test_consumer.py      # LoopConsumer
├── test_dispatch.py      # SlashDispatcher
├── test_formatters.py    # render_*
└── test_commands/
    ├── test_system.py    # /help, /status, /mode, /budget, /quit
    ├── test_model_cmds.py
    ├── test_file_cmds.py
    ├── test_memory_cmds.py
    └── test_sandbox_cmds.py
```

### Mocks disponibles

- **`FakeTUI`** : simule l'interface (transcript, state)
- **`FakeBus`** : simule le bus (publish/subscribe)
- **`FakeLLM`** : simule un LLM (utilisé par `--mock-llm`)
- **`fake_run_loop`** : simule `run_autonomous`

### Test manuel avec mock

```bash
# Pas besoin d'Ollama
forge chat --mock-llm

# Dans la TUI :
> /run "test"
# Le FakeLLM répond avec des événements prédéfinis
```

---

## 8. Debug

### Logs

Pendant la TUI, les logs sont **redirigés** vers `logs/forgecode_tui.log` (pas visibles dans le terminal, pour ne pas casser l'affichage).

```bash
tail -f forgecode_tui.log
```

### Variables d'environnement

| Variable | Effet |
|---|---|
| `FORGECODE_LOG_LEVEL` | Niveau de log (`DEBUG`, `INFO`, `WARNING`) |
| `FORGECODE_TUI_DEBUG` | Mode debug TUI (affiche les événements bruts) |

### Diagnostic

```bash
# Vérifier le bus
python -c "
from forgecode.agents.orchestrator.events.bus import AgentEventBus, EventKind
print('bus OK')
"

# Vérifier la mémoire procédurale
python -c "
from forgecode.memory.procedural import build_default_procedural_memory
import asyncio
print(asyncio.run(build_default_procedural_memory().stats()))
"

# Vérifier les modèles configurés
forge config
```

### Erreurs courantes

| Erreur | Cause | Solution |
|---|---|---|
| `ModuleNotFoundError: prompt_toolkit` | Extra `[tui]` non installé | `pip install -e ".[dev,tui]"` |
| `forge chat -p "..."` sans `--autonomous` | Headless ReAct non implémenté | Utiliser `--autonomous` ou la TUI |
| Logs invisibles dans le terminal | Redirection vers `forgecode_tui.log` | `tail -f forgecode_tui.log` |

---

## 9. Limitations connues

### Fonctionnalités manquantes

- **Headless ReAct** : `forge chat -p "..."` sans `--autonomous` renvoie une erreur
- **Persistance de session** : pas de `forge --resume`
- **Multi-sessions** : une seule TUI à la fois
- **Streaming token par token** : la réponse est affichée en bloc
- **Copie presse-papier** : pas de `Ctrl+Y`
- **Historique des commandes** : pas de `↑`/`↓` dans le composer

### Dette technique

- **Tests commandes** : couverture partielle (`test_model_cmds.py`, `test_file_cmds.py`, `test_memory_cmds.py`, `test_sandbox_cmds.py` à compléter)
- **Tests d'application** : `test_app.py` avec `create_pipe_input` à ajouter
- **`docs/BUGS.md`** : à mettre à jour

### Points de vigilance

- **`reviewer_llama`** : backend `llama_cpp`, GGUF path validé. À tester sur un run complet.
- **`sys.exit(0)`** dans `_root_callback` : nécessaire pour Typer.
- **Logs** : redirigés vers `forgecode_tui.log` (voir Debug).

---

## 10. Roadmap

### Court terme

- [x] **B.5.4** : `/run` modes `react` / `auto` (v0.9.2)
- [ ] **Tests commandes** : compléter `test_model_cmds.py`, `test_file_cmds.py`, `test_memory_cmds.py`, `test_sandbox_cmds.py`
- [ ] **`docs/BUGS.md`** : mise à jour (dette #35 résolue)

### Moyen terme

- [ ] **Boucle ReAct dans la TUI** (mode `react`)
- [ ] **Persistance de session** (`forge --resume`)
- [ ] **Multi-sessions** dans la TUI
- [ ] **Détection de conflits** entre modèles (`reviewer_llama` vs Ollama)

### Long terme

- [ ] **Prompt streaming** (token par token dans le transcript)
- [ ] **Screenshots** dans `docs/TUI.md`
- [ ] **Changelog** `v0.9.0` : refonte TUI

---

## Voir aussi

- [README.md](../README.md) — vue d'ensemble du projet
- [docs/CHANGELOG.md](./CHANGELOG.md) — historique des versions
- [docs/BUGS.md](./BUGS.md) — bugs connus et dettes
- [Code source `chat/tui/`](../src/forgecode/chat/tui/) — implémentation

---

**Dernière mise à jour** : 2026-12-12 (Phase TUI, v0.9.0)
