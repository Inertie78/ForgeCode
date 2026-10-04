# Politique de qualité — ForgeCode

Ce document décrit la politique de complexité et les exceptions acceptées.

## Outils

- **pylint** : 10.00/10 requis (aucune exception)
- **Xenon** : `--max-absolute B`, `--max-modules B`, `--max-average A`
- **Radon** : informatif (`--min C`), non bloquant

## Politique Xenon

Seuil : `--max-absolute B`. Aucun bloc ne doit dépasser B.

### Exceptions acceptées (C)

Les blocs suivants sont en C et **acceptés** car leur complexité est
**inhérente au métier** (orchestration, parsing, scoring) ou **fausse**
(dataclass avec beaucoup de champs). Refactorer nuirait à la lisibilité
sans gain réel.

| Fichier | Bloc | Rang | Justification |
|---|---|---|---|
| `benchmarks/ranking/run.py` | `main` | C | CLI orchestrateur |
| `benchmarks/agentic/report.py` | `render_markdown` | C | Rendu multi-sections |
| `benchmarks/agentic/report.py` | `aggregate_by_spec` | C | Agrégation multi-critères |
| `benchmarks/agentic/sandbox.py` | `_run_pytest` | C | Exécution sandbox (subprocess) |
| `benchmarks/agentic/scorer.py` | `score_workflow` | C | Scoring multi-étapes |
| `benchmarks/agentic/workflow_orch.py` | `find_solution_in_workspace` | C | Recherche tolérante |
| `benchmarks/agentic/workflow_llm.py` | `run_workflow` | C | Orchestrateur de workflow |
| `benchmarks/agentic/harness.py` | `finalize` | C | Agrégation de 15+ métriques |
| `benchmarks/agentic/harness.py` | `CellSummaryAgentic` | C | Dataclass (faux positif) |
| `benchmarks/agentic/run.py` | `_execute_orch` | C | CLI orchestrateur |
| `benchmarks/simple/report.py` | `_aggregate_by_backend` | C | Agrégation multi-critères |
| `benchmarks/simple/scorer.py` | `_try_parse_json` | C | Parser tolérant (4 formats) |
| `benchmarks/simple/scorer.py` | `score_code` | C | Scorer multi-critères |
| `benchmarks/simple/harness.py` | `finalize` | C | Agrégation de 10 métriques |
| `chat/commands/system_commands.py` | `auto` | C | Orchestration chat |

### Blocs corrigés (v0.7.1)

| Fichier | Bloc | Avant | Après | Méthode |
|---|---|---|---|---|
| `benchmarks/agentic/report.py` | `compute_alerts` | **F** | **disparu** | 9 helpers `_alert_*` + `_make_alert` |
| `benchmarks/agentic/harness.py` | `finalize` | D | C | Helpers `_mean_or_zero`, `_rate` |
| `chat/commands/system_commands.py` | `auto` | E | C | Helpers de validation |
| `benchmarks/simple/harness.py` | `finalize` | E | C | Helpers `_extract_metric`, `_mean_or_zero` |
| `benchmarks/simple/harness.py` | `CellSummary` | C | disparu | `finalize` raccourci |
| `benchmarks/simple/harness.py` | `run_benchmark` | C | disparu | Helpers `_run_ollama_cells`, `_run_llama_cpp_cells` |

### Blocs corrigés (v0.7.1-phase5-fixes, 2026-10-04)

Aucun nouveau bloc hors seuil identifié cette session. Les fichiers
touchés (deadlock reviewer, post_handler, normalisation patch,
pre_generation) restent sous le seuil B.

## Règles

1. **Aucune exclusion** de fichier pour raison de complexité.
2. **Aucun relèvement** de seuil sans audit documenté.
3. **Toute exception** doit être listée dans ce document avec justification.
4. **Boy scout rule** : si on touche un bloc C, on en profite pour le refactorer.
5. **Audit trimestriel** : revoir la liste des exceptions.

## Fichiers à scinder (> 400 lignes)

Voir `docs/BUGS.md` section « Fichiers à scinder » pour la liste complète.

### Nouveaux fichiers > 400 lignes (session 2026-10-04)

| Fichier | Lignes | Priorité |
|---|---|---|
| `agents/orchestrator/executor/step/logging.py` | ~280 | 🟢 OK |
| `agents/orchestrator/executor/step/pre_generation.py` | ~160 | 🟢 OK |
| `agents/orchestrator/executor/types.py` | ~25 | 🟢 OK |

## Historique

- **2026-10-04** : Phase 5 polish. Les fichiers touchés cette session
  restent **sous 400 lignes** (pas de nouveaux candidats à scinder).
  Aucun nouveau bloc hors seuil identifié (deadlock reviewer,
  post_handler no-op, normalisation patch, pre_generation cascade).
- **2026-10-03** : audit initial post-v0.7.0. 15 blocs hors seuil identifiés
  (1 F + 14 C). Le F (`compute_alerts`) est corrigé → disparu. 2 blocs D/E
  corrigés. 14 C acceptés et documentés.
