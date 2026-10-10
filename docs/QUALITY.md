# Politique de qualité — ForgeCode

Ce document décrit la politique de complexité, les exceptions acceptées
et les tools déterministes introduits en Phase B (v0.8.1).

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

### Blocs corrigés (v0.8.1 — Phase B, 2026-10-10)

| Fichier | Bloc | Avant | Après | Méthode |
|---|---|---|---|---|
| `benchmarks/agentic/harness.py` | `_finalize_quality` | C | **disparu** | Helpers `_apply_quality_means` + `_apply_quality_counters` |
| `benchmarks/agentic/report.py` | `aggregate_by_spec` | C | **disparu** | Helpers `_aggregate_quality` + `_build_spec_row` |
| `benchmarks/agentic/report.py` | `render_markdown` (boucle spec) | C | voir note | Extraction `_render_spec_section` (reste C, voir ci-dessous) |

**Note** : `render_markdown` reste en C après extraction car il agrège
**5 sections markdown** (alertes, résumé, détail, technique, etc.).
Il reste dans la liste des exceptions acceptées ci-dessus.

## Tools déterministes (Phase B)

En plus des tools qualité (`run_pylint`, `run_xenon`), deux tools
**déterministes** ont été ajoutés pour le refactoring multi-fichiers.

### `extract_to_file`

**Rôle** : extraire du code d'un fichier source vers un nouveau
fichier cible, en utilisant un LLM pour la génération.

**Args** : `source`, `target`, `instructions`, `language` (défaut python)

**Comportement** :
1. Lit `source`
2. Appelle le LLM avec un prompt **refactoring enrichi**
3. Écrit le contenu dans `target` (le pipeline s'en charge)
4. Déclenche le quality gate sur `target`

**Note** : le tool retourne le contenu ; **c'est le handler qui écrit**.
Cela garantit la cohérence avec le backup, le reviewer et le gate.

### `auto_refactor`

**Rôle** : split déterministe des fonctions complexes Python
(pattern guards + corps).

**Args** : `path`, `max_rank` (défaut `"B"`), `normalize` (défaut `False`)

**Comportement** :
1. Analyse AST : détecte les fonctions avec **rank > max_rank**
2. Détecte le pattern **"guards + setup + corps"** :
   - Guards : `if cond: return X` consécutifs en début
   - Setup : assignations simples avant les guards
   - Corps : ≥ 3 statements après
3. Split en 2 : fonction principale (guards + appel helper)
   + helper (corps)
4. Boucle récursive (max 3 itérations) jusqu'à stabilité
5. Normalisation AST si `normalize=True`

**Aucun appel LLM.** Idempotent.

**Limitations v1** :
- Un seul pattern détecté (guards + corps)
- Pas de split en cascade (dette #29-bis)
- La normalisation AST (`normalize=True`) supprime les commentaires

### Utilisation dans une tâche

```json
{
  "type": "edit",
  "tool": "extract_to_file",
  "source": "monolith.py",
  "target": "models.py",
  "instructions": "The User, Order, Product classes with imports."
},
{
  "type": "edit",
  "tool": "auto_refactor",
  "path": "models.py",
  "max_rank": "B",
  "normalize": true
}
