# CLI `forge` — Référence

## `forge` (sans argument) — TUI

Lance la TUI ForgeCode (interface prompt_toolkit scrollable).

```bash
forge
```

C'est l'interface principale de ForgeCode :
- **transcript** scrollable (PgUp/PgDn/molette)
- **status bar** (mode, budget, mémoire, follow, spinner)
- **composer** avec autocomplétion des slash-commands

### Slash-commands

| Commande | Effet |
|---|---|
| `/help` | Liste des commandes |
| `/status` | État actuel (mode, budget, follow) |
| `/mode react\|auto\|autonomous` | Change le mode |
| `/budget <n>` | Budget max d'itérations |
| `/run <objective>` | Lance un `AutonomousLoop.run()` |
| `/model list` | Liste les modèles |
| `/model current` | Modèle courant |
| `/model use <name>` | Change de modèle |
| `/files` | Liste les fichiers du workspace |
| `/memory stats` | Stats mémoire procédurale |
| `/memory forget <id>` | Supprime un record |
| `/memory show <id>` | Détail d'un record |
| `/sandbox` | Permissions sandbox |
| `/quit` / `/exit` | Quitte la TUI |

### Mode mock (dev sans Ollama)

```bash
forge chat --mock-llm
```

Lance la TUI avec un LLM factice (réponses canned). Utile pour tester
l'interface sans dépendre d'Ollama.

### Logs

Pendant que la TUI tourne, les logs sont redirigés vers
`logs/forgecode_tui.log` (sinon ils casseraient l'affichage).
Consultez-les avec `tail -f logs/forgecode_tui.log` dans un autre terminal.

---

Le CLI unifié `forge` regroupe toutes les commandes de ForgeCode.

## Vue d'ensemble

```bash
forge --help
```

```text
Commands:
  chat          Lance le chat interactif ForgeCode.
  benchmark     Lance le benchmark agentique (orch, llm, llm-prod, simple).
  rank          Génère le classement pondéré des modèles.
  context-rank  Benchmark de ranking de contexte (lexical/bm25/sbert/hybrid).
  repo-map      Génère une Repo Map compacte du projet, pondérée par centralité.
  config        Affiche la configuration active.
  version       Affiche la version de ForgeCode.
```

---

## `forge chat`

Lance le chat interactif ForgeCode.

### Usage

```bash
forge chat                          # ReAct interactif
forge chat --auto                   # ReAct autonome
forge chat --autonomous             # AutonomousLoop (plan → act → evaluate × N)
forge chat --autonomous --recall    # + mémoire procédurale (SBERT)
forge chat --autonomous -p "..."    # one-shot, non-interactif
```

### Options

| Option | Défaut | Description |
|---|---|---|
| `--auto` | `False` | Mode ReAct autonome (flow.py) |
| `--autonomous` | `False` | `AutonomousLoop` (bloc 34) |
| `--recall` | `False` | Active `ProceduralMemory` (SBERT ~400 MB) |
| `-p/--objective` | `None` | Objectif one-shot (mode non-interactif) |

### Exemples

**Chat interactif classique** :

```bash
forge chat
```

**AutonomousLoop one-shot** :

```bash
forge chat --autonomous -p "Add a --verbose flag to doctor"
```

**AutonomousLoop + recall** (mémoire procédurale) :

```bash
forge chat --autonomous --recall -p "Add a test for foo"
```

**Note** : `--auto` et `--autonomous` sont **distincts** :

- `--auto` = `flow.py` (ReAct, `MAX_ITERATIONS=3`)
- `--autonomous` = `AutonomousLoop` (bloc 34, budget 10 iter / 600 s / 100k tokens)

---

## `forge benchmark`

Lance le benchmark agentique.

### Lister les tâches et specs

```bash
forge benchmark --list-tasks
forge benchmark --list-specs
```

### Lancer un benchmark

```bash
forge benchmark --mode orch --runs 3
forge benchmark --mode llm --runs 3
forge benchmark --mode llm-prod --runs 3
forge benchmark --spec llama3.1-8b-q4km-ollama --task fibonacci
forge benchmark --task algo --runs 1        # debugging rapide

# Avec une config multi-modèles
forge benchmark --mode orch --models-config config/models_7b.json
```

### Options principales

| Option | Description |
|---|---|
| `--mode {llm,llm-prod,orch}` | Mode de benchmark (défaut : llm) |
| `--runs N` | Nombre de runs par tâche |
| `--spec SPEC_ID` | Limiter à une spec (mode llm) |
| `--spec-orch SPEC_ID` | Limiter à une orch spec (mode orch) |
| `--task TASK_ID` | Limiter à une tâche |
| `--specs-file PATH` | Fichier de specs personnalisé |
| `--models-config PATH` | Fichier models.json |
| `--warmup N` | Runs de warmup (non scorés) |
| `--max-debug N` | Nombre max d'itérations de debug |
| `--timeout S` | Timeout par run (secondes) |
| `--no-save` | Ne pas sauvegarder le rapport |
| `-q`, `--quiet` | Sortie silencieuse |

### Via Makefile

Le Makefile fournit des raccourcis pour les cas fréquents :

```bash
make bench-list           # Lister les tâches
make bench-7b             # 7b sur 13 tâches
make bench-14b            # 14b sur 13 tâches
make bench-32b            # 32b sur 13 tâches
make bench-qwen3-27b      # qwen3.6:27b sur 13 tâches
make bench-qwen3-30b      # qwen3-coder:30b sur 13 tâches
make bench-all            # 3 modèles × 13 tâches (~16h)
make bench-all-configs    # 5 configs × 13 tâches (~26h)
make bench-multi          # 3 modèles × 7 tâches clés
make bench-quick-tasks    # 3 tâches rapides
make bench-refactor       # 4 tâches de refactoring
make bench-quality        # 2 tâches de qualité
make bench-task TASK=refactor_split MODEL=7b
make bench-report         # Tableau comparatif
make bench-clean          # Nettoyer les runs
```

Voir `docs/BENCHMARK_AGENTIC.md` pour le guide complet.

---

## `forge context-rank`

Benchmark de ranking de contexte (sélection de fichiers).

### Lancer un benchmark

```bash
forge context-rank                            # 4 stratégies (stdout Markdown)
forge context-rank --strategies sbert         # une seule stratégie
forge context-rank --format json              # JSON au lieu de Markdown
forge context-rank --output /tmp/report.md    # dans un fichier
forge context-rank --top-k 20                 # top-20 (défaut 10)
```

### Options principales

| Option | Description |
|---|---|
| `--dataset PATH` | Dataset JSON (défaut : `forgecode_queries.json`) |
| `--strategies LIST` | Stratégies séparées par virgules (défaut : `lexical,bm25,sbert,hybrid`) |
| `--output PATH` | Fichier de sortie (`.json` → JSON, sinon Markdown) |
| `--format {markdown,json}` | Format explicite (override l'extension) |
| `--top-k N` | Nombre de résultats par requête (min 10) |

### Via Makefile

```bash
make context-rank                   # 4 stratégies (Markdown)
make context-rank-sbert             # sbert uniquement
make context-rank-bm25              # bm25 uniquement
make context-rank-lexical           # lexical uniquement
make context-rank-hybrid            # hybrid uniquement
make context-rank-sbert-mpnet       # bench all-mpnet-base-v2
make context-rank-sbert-minilm      # bench all-MiniLM-L6-v2
make context-rank-md                # rapport Markdown dans reports/
make context-rank-json              # rapport JSON dans reports/
make context-rank-reports           # les deux formats
make context-rank-top-k TOP_K=20    # top-20
make context-rank-download-all      # télécharger les modèles SBERT
make context-rank-clean             # nettoyer les rapports
make context-rank-list              # lister les datasets
```

### Offline par défaut

Les cibles `make context-rank-*` utilisent `HF_HUB_OFFLINE=1`
(aucun appel HuggingFace). Le modèle SBERT doit être en cache
(`make context-rank-download-all`).

Voir `docs/CONTEXT.md` pour les détails (D-RANK-1/4, offline, cache).

---

## `forge repo-map`

Génère une Repo Map compacte du projet, pondérée par centralité
(PageRank sur les imports).

### Usage

```bash
forge repo-map                          # texte (prompt-ready LLM)
forge repo-map --format json            # JSON (debug, replay)
forge repo-map --budget 4000            # budget tokens
forge repo-map /path/to/project         # racine explicite
forge repo-map --output /tmp/rm.txt     # dans un fichier
```

### Options

| Option | Défaut | Description |
|---|---|---|
| `[root]` | `.` | Racine du projet (positionnel) |
| `--format`, `-f` | `text` | `text` (LLM-ready) ou `json` (debug) |
| `--budget`, `-b` | `2000` | Budget en tokens |
| `--output`, `-o` | `None` | Fichier de sortie |

### Exemple de sortie

```text
# Repo Map (.) — 47 files, 1987/2000 tokens

src/forgecode/core/context/context_manager.py  [0.042]
  class ContextManager
    def build_context(query: str) -> list[dict]
    def __init__(workspace_root, max_tokens=4096, ...)
  def _resolve_ranker(...)  # internal

src/forgecode/core/indexer/analyzer.py  [0.038]
  class ProjectAnalyzer
    def analyze_file(path: str, content: str) -> FileAnalysis | None
```

### Via Makefile

```bash
make repo-map                  # texte sur le projet courant
make repo-map-bench            # benchmark offline (multi-budgets)
```

### Notes

- **Format texte** : prompt-ready LLM (style aider), `# internal` pour
  les symboles privés (`_`), signature tronquée à 80 chars.
- **Format JSON** : debug/replay, déterministe (`sort_keys=True`).
- **Budget** : 2000 par défaut (aligné sur `ContextManager`). Au-delà
  de 4000, le contexte devient peu discriminant.
- **Fail-safe** : si la Repo Map échoue (projet inaccessible, erreur
  I/O), le tool retourne `success=False` avec un message d'erreur.
- **Une seule passe** : scan + AST + graph en une passe (via
  `build_project_summary_with_analyses`).

Voir `docs/REPO_MAP.md` pour les détails (architecture, limites,
benchmark).

---

## `forge rank`

Génère le classement pondéré des modèles.

### Lister les profils

```bash
forge rank --list-profiles
```

### Classer

```bash
forge rank                       # profil par défaut (quality)
forge rank --profile speed       # profil "speed"
forge rank -q --no-save          # silencieux, sans sauvegarde
```

### Options principales

| Option | Description |
|---|---|
| `--profile NAME` | Profil de classement |
| `--agentic-runs DIR` | Dossier des runs agentiques |
| `--simple-runs DIR` | Dossier des runs simples |
| `--report-path PATH` | Chemin du rapport markdown |
| `--runs-dir DIR` | Dossier des runs |
| `--no-save` | Ne pas sauvegarder |
| `-q`, `--quiet` | Sortie silencieuse |

---

## `forge config`

Affiche la configuration active.

```bash
forge config          # affichage lisible
forge config --json   # JSON brut
```

---

## `forge version`

Affiche la version de ForgeCode et de Python.

```bash
forge version
```

```text
ForgeCode 0.9.3
Python 3.11.x
```

---

## Qualité (Makefile)

En plus des commandes `forge`, le Makefile fournit les cibles de qualité :

```bash
make quality           # suite complète : lint + complexity + maintainability + size + test
make lint              # pylint 10.00/10
make test              # 3808 tests
make complexity        # radon + xenon (0 bloc C — dette #35 résolue)
make maintainability   # radon mi
make size              # radon raw
```

Voir `docs/QUALITY.md` pour le guide complet.

---

## Compatibilité

L'ancien point d'entrée `python main.py <commande>` reste fonctionnel :

```bash
python main.py chat        # équivalent à `forge chat`
python main.py version     # équivalent à `forge version`
```

Les commandes historiques `python -m forgecode.benchmarks.agentic.run`
restent également disponibles (compat).

## Aide contextuelle

Chaque commande supporte `--help` (délégué au CLI argparse sous-jacent) :

```bash
forge benchmark --help
forge rank --help
forge context-rank --help
forge repo-map --help
forge chat --help
forge config --help
```
