# ForgeCode — Orientation

Guide pour comprendre le projet rapidement, que tu sois :

- Toi, après 2 semaines d'absence
- Toi, après 6 mois d'absence
- Une personne qui voudrait reprendre le projet

**Objectif** : passer de "je ne sais plus rien" à "je peux
modifier du code" en moins de 30 minutes.

---

## En 3 paragraphes

ForgeCode est un **clone open source de Claude Code** : un agent
développeur autonome local, capable de lire un projet, comprendre
une demande en langage naturel, générer un plan, modifier du code,
lancer des tests, corriger ses erreurs.

**Architecture** : un orchestrateur (`agents/orchestrator/`) pilote
une équipe d'agents spécialisés (planner, coding, reviewer, debugger,
architect), qui utilisent des tools (filesystem, shell, AST, git,
project) pour agir sur un workspace isolé. Le tout est async-first,
fortement typé, et testé (2642+ tests, Pylint 10/10, Pyright 0).

**Usage** : `python -m forgecode chat` (interactif) ou
`python -m forgecode chat --auto` (mode autonome). Les LLMs sont
locaux (Ollama, llama.cpp).

---

## Machines

**Machine principale** : PC fixe (Debian 12, Ryzen 5 7600X, RTX 3060
12 Go, 61 Go RAM). C'est ici que le projet est développé, testé et
utilisé.

Voir `docs/MACHINES.md` pour la config complète (9 modèles, VRAM,
Ollama, llama.cpp, Continue.dev).

**Modèles principaux** (rôles → modèles réels) :

| Rôle | Modèle |
|------|--------|
| planner | qwen2.5-coder:14b |
| coding | deepseek-coder-v2:16b |
| debugger | deepseek-r1:14b |
| analysis | deepseek-r1:14b |
| reviewer | llama3.1-8b GGUF (llama.cpp) |
| architect | qwen2.5-coder:14b |
| fallback | phi3:medium |

**Context window** :

- Modèles Ollama : `num_ctx = 4096` par défaut (8192 possible)
- Reviewer llama.cpp : `n_ctx = 8192` (tourne en prod)

---

## Entrées principales

### Pour lancer ForgeCode

| Fichier | Rôle |
|---------|------|
| `src/forgecode/cli/app.py` | Point d'entrée CLI (typer) |
| `src/forgecode/__main__.py` | `python -m forgecode` |
| `src/forgecode/chat/runtime/chat_loop.py` | Boucle interactive |

### Pour comprendre le pipeline

| Fichier | Rôle |
|---------|------|
| `src/forgecode/agents/orchestrator/base.py` | Orchestrateur principal (`handle`, `handle_with_meta`) |
| `src/forgecode/agents/orchestrator/planner_flow/flow.py` | Boucle planner → executor → review |
| `src/forgecode/agents/orchestrator/executor/plan_runner.py` | Exécution d'un plan step par step |
| `src/forgecode/agents/orchestrator/step_dispatcher/dispatcher.py` | Routage des steps vers leurs handlers |

### Pour ajouter un tool

| Fichier | Rôle |
|---------|------|
| `src/forgecode/tools/base_tool.py` | Classe de base `Tool` + `ToolResult` |
| `src/forgecode/agents/orchestrator/tool_registry/catalog.py` | Catalogue des tools |
| `src/forgecode/agents/orchestrator/handlers/edit/registry.py` | Registre des handlers edit |

### Pour toucher au contexte

| Fichier | Rôle |
|---------|------|
| `src/forgecode/core/context/context_manager.py` | Orchestrateur du contexte |
| `src/forgecode/core/context/context_builder.py` | Packing dans un budget tokens |
| `src/forgecode/core/context/tokenizer.py` | Estimation de tokens |

### Pour toucher aux LLMs

| Fichier | Rôle |
|---------|------|
| `src/forgecode/models/core/base.py` | `BaseLLM`, `CompletionRequest`, `CompletionResponse` |
| `src/forgecode/models/core/model_manager.py` | Gestion des modèles (chargement, rôles) |
| `src/forgecode/models/core/lazy_llm.py` | Proxy LLM (chargement à la demande) |
| `src/forgecode/models/backends/ollama/` | Backend Ollama |
| `src/forgecode/models/backends/llama_cpp/` | Backend llama.cpp |

---

## Les 5 décisions architecturales clés

### 1. Async-first, partout

Toutes les méthodes critiques sont `async def`. Les I/O bloquants
sont wrappés dans `asyncio.to_thread()`. Le parallélisme est
contrôlé par un `asyncio.Semaphore` global.

**Raison** : ForgeCode doit pouvoir exécuter plusieurs tools en
parallèle sans bloquer l'event loop.

### 2. Mono-instance LLM

Un seul LLM chargé à la fois. Si un nouveau modèle est demandé,
l'ancien est déchargé avant.

**Raison** : contrainte matérielle (VRAM limitée sur les GPU
grand public). Un seul 8B Q4 tient dans 6 Go de VRAM.

### 3. `LazyLLM` : chargement à la demande

Un proxy `LazyLLM` est injecté partout. Il ne charge le modèle
réel qu'au premier appel d'inférence.

**Raison** : éviter de charger tous les modèles au boot, éviter
les OOM et les segfaults liés aux évictions.

### 4. Le workspace est le seul lieu d'écriture

Tous les tools écrivent dans `workspace/`. La sandbox
(`SandboxManager`) empêche toute évasion.

**Raison** : sécurité. L'agent ne peut pas casser ta machine
ou modifier ton vrai projet.

### 5. Un chantier = un commit atomique

Chaque modification du code doit être :
- Testée (tests verts)
- Lint (Pylint 10/10, Pyright 0)
- Complexité contrôlée (Xenon B)
- Un seul commit

**Raison** : historique propre, rollback facile, régression
détectable immédiatement.

---

## Comment lancer les tests, le bench, le chat

### Tests

```bash
# Suite complète
pytest

# Tests rapides (sans E2E)
pytest -x --ignore=tests/e2e

# Une catégorie
pytest tests/core/ -v
```

### Bench

```bash
# Bench simple (LLM direct)
python -m forgecode.benchmarks.simple.run

# Bench agentique
python -m forgecode.benchmarks.agentic.run --list-specs
python -m forgecode.benchmarks.agentic.run --spec <id> --task <id>
```

### Chat

```bash
python -m forgecode chat
python -m forgecode chat --auto
```

Voir `CHEATSHEET.md` pour plus de commandes.

---

## Où chercher quand on veut modifier X

| Je veux... | Fichier(s) à regarder |
|------------|----------------------|
| Changer un prompt | `src/forgecode/prompts/autonomous/*.md` |
| Ajouter un tool | `src/forgecode/tools/` + catalogue |
| Modifier le planner | `src/forgecode/agents/specialized/planner/` |
| Toucher au ranking | `src/forgecode/core/context/ranking/` |
| Ajouter un backend LLM | `src/forgecode/models/backends/` |
| Modifier la sandbox | `src/forgecode/sandbox/` |
| Ajouter une slash command | `src/forgecode/chat/runtime/router.py` |
| Toucher au scoring bench | `src/forgecode/benchmarks/agentic/scorer/` |
| Modifier la config | `src/forgecode/core/config.py` + `config/settings.json` |
| Voir les dettes actives | `docs/BUGS.md` |
| Voir la roadmap | `docs/ROADMAP.md` |

---

## Conventions du projet

- Python 3.12+, async-first
- Typage strict (`from __future__ import annotations`, Protocols,
  dataclasses frozen)
- Fichier < 500 LOC
- Xenon : 0 bloc C
- Pylint : 10/10
- Pyright : 0
- Pre-commit : 7/7
- Un chantier = un commit atomique
- Rétrocompatibilité stricte

Voir `CONTRIBUTING.md` (à créer) pour plus de détails.

---

## Où sont les docs

| Sujet | Fichier |
|-------|---------|
| Roadmap 3 vagues | `docs/ROADMAP.md` |
| Dettes/bugs | `docs/BUGS.md` |
| Qualité/lint | `docs/QUALITY.md` |
| Bench simple | `docs/BENCHMARK.md` |
| Bench agentique | `docs/BENCHMARK_AGENTIC.md` |
| CLI | `docs/CLI.md` |
| Config | `docs/CONFIG.md` |
| Onboarding | `docs/GETTING_STARTED.md` |
| Diagnostic agents | `docs/DIAGNOSTIC_AGENTS.md` |
| Diagnostic orchestrateur | `docs/DIAGNOSTIC_ORCH.md` |
| Changelog | `docs/CHANGELOG.md` |
| Suivi par bloc | `docs/suivi/bloc_*/` |
| Backlog | `docs/suivi/backlog/` |
| Améliorations futures | `docs/IMPROVEMENTS.md` |

---

## Historique du projet

- **Blocs 1–5** : fondations (core, CLI, LLM, agents, tools)
- **Bloc 6** : contexte (ranking + summarizer) — en cours
- **Blocs 7–9** : mémoire, indexer, prompts
- **Blocs 10–30** : sandbox, tests, packaging, polish
- **Bloc 28** : self-improve workflow (design only, conditionnel)

Voir `docs/ROADMAP.md` pour la vision complète.

---

## Si je dois m'absenter longtemps

1. **Note où j'en suis** dans `docs/suivi/bloc_X/journal.md`
2. **Commit tout ce qui est prêt** (working tree clean)
3. **Push sur GitHub** (`git push origin master`)
4. **Vérifie que les tests passent** une dernière fois
5. **Au retour** : lis ce fichier, `CHEATSHEET.md`, puis
   `docs/suivi/bloc_X/README.md` pour reprendre le bloc en cours.
