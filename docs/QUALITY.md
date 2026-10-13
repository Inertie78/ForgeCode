# Politique de qualité — ForgeCode

Ce document décrit la politique de complexité, les exceptions acceptées
et les tools déterministes introduits en Phase B (v0.8.1).

## Outils

- **pylint** : 10.00/10 requis (aucune exception)
- **Xenon** : `--max-absolute B`, `--max-modules B`, `--max-average A`
- **Radon** : informatif (`--min C`), non bloquant

## Politique Xenon

Seuil : `--max-absolute B`. Aucun bloc ne doit dépasser B.

### Politique actuelle (2026-10-13) : 0 bloc C

Depuis la résolution de la dette #35 (« Xenon B partout + split des
fichiers > 500 LOC »), **aucun bloc du projet n'est en C ou au-dessus**.

- `make complexity` passe sans erreur xenon pour la première fois.
- Le seuil `--max-absolute B` est **strictement respecté**.
- Les anciennes « exceptions acceptées » (15 blocs C documentés en
  v0.7.1 → v0.8.5) ont **toutes été résolues** par refactoring
  (16 fichiers, 9 packages créés).

Voir la section « Blocs corrigés » ci-dessous pour l'historique.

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
| `benchmarks/agentic/report.py` | `render_markdown` (boucle spec) | C | voir note | Extraction `_render_spec_section` |

### Blocs corrigés (v0.8.6 — Dette #35, 2026-10-13)

Chantier « Xenon B partout + split des fichiers > 500 LOC » :
**19 blocs C → 0**. 16 fichiers refactorés, 9 packages créés.

Fichiers transformés en packages (9) :

| Fichier | LOC | Package | Modules |
|---|---|---|---|
| `benchmarks/agentic/report.py` | 746 | `report/` | 6 |
| `benchmarks/agentic/scorer.py` | 700 | `scorer/` | 7 |
| `benchmarks/agentic/workflow_orch.py` | 736 | `workflow_orch/` | 8 |
| `benchmarks/agentic/harness.py` | 617 | `harness/` | 7 |
| `benchmarks/agentic/run.py` | 572 | `run/` | 8 |
| `benchmarks/agentic/sandbox.py` | 457 | `sandbox/` | 7 |
| `benchmarks/simple/scorer.py` | 457 | `scorer/` | 8 |
| `tools/system/auto_refactor/analyzer.py` | 833 | `analyzer/` | 8 |
| `agents/orchestrator/planner_flow/steps_cleanup.py` | 537 | `steps_cleanup/` | 5 |

Fichiers découpés en fonctions (7) :

| Fichier | Fonction découpée |
|---|---|
| `benchmarks/agentic/workflow_llm.py` | `_run_sandbox_with_retries` |
| `benchmarks/ranking/run.py` | `main` |
| `benchmarks/simple/harness.py` | `CellSummary.finalize` |
| `benchmarks/simple/report.py` | `_aggregate_by_backend` |
| `agents/specialized/reviewer_strict.py` | `ReviewerStrictAgent.run` |
| `chat/commands/system_commands.py` | `SystemCommands.auto` |
| `tools/system/auto_refactor/splitter.py` | `_render_regions_split` |

**Résultat** :

| Métrique | Avant | Après |
|---|---|---|
| Blocs C (xenon) | 19 | **0** |
| Tests | 2611 | 2611 |
| Pylint | 10.00/10 | 10.00/10 |

Commits : `cbda603` → `4994ffd`.

---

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
(pattern guards + corps, avec fallback « régions »).

**Args** : `path`, `max_rank` (défaut `"B"`), `normalize` (défaut `False`)

**Comportement** :
1. Analyse AST : détecte les fonctions avec **rank > max_rank**
2. Détecte le pattern **"guards + setup + corps"** :
   - Guards : `if cond: return X` consécutifs en début
   - Setup : assignations simples avant les guards
   - Corps : ≥ 3 statements après
3. **Fallback « régions »** (v0.8.2, #29-bis) : si les guards ne sont
   pas consécutifs, découpe en régions `_check_N` (setup + guards)
   avec héritage transitif des setups
4. Split en 2 : fonction principale (guards + appel helper)
   + helper(s) (corps ou régions)
5. Boucle récursive (max 3 itérations) jusqu'à stabilité
6. Normalisation AST si `normalize=True`

**Aucun appel LLM.** Idempotent.

**Limitations v1** :
- Un seul pattern détecté par passe (guards + corps, ou régions)
- La normalisation AST (`normalize=True`) supprime les commentaires
**Optimisation #29-ter** (2026-10-13) : les setups partagés sont
calculés UNE SEULE FOIS dans la fonction principale et passés en
paramètres aux helpers. Zéro duplication entre helpers.

Exemple :

```python
def _is_valid_check(self):
    parts = self.email.split('@')          # calculé 1×
    if not self._check_1(parts):
        return False
    local, domain = parts                  # calculé 1×
    if not self._check_2(local, domain):
        return False
    ...
```

**Structure du package `splitter/`** (refactoring #29-ter) :

- `splitter/__init__.py` : API publique (`split_function`)
- `splitter/common.py` : helpers partagés (indentation, extraction AST)
- `splitter/classic.py` : cas guards + 1 helper
- `splitter/regions.py` : cas multi-régions avec paramètres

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
```
---
## Mesure qualité dans le bench (#31-bis)

Le bench agentique alimente désormais la dimension **qualité**
(poids 25% opt-in) du scorer.

### Comment ça marche

Pour chaque tâche qui déclare `expected.quality`, le runner :

1. **Avant** le workflow : mesure pylint + xenon sur
   `expected.quality.files` (fichiers qui n'existent pas encore
   → `(None, None)`).
2. **Après** le workflow : mesure pylint + xenon sur les mêmes
   fichiers (désormais produits).
3. Injecte `_quality_metrics` dans la tâche → le scorer active
   le poids `WEIGHT_QUALITY`.

### Agrégation

| Métrique | Méthode |
|---|---|
| Pylint | Moyenne des scores par fichier |
| Xenon | Rang max (le pire fichier) |

### Format `expected.quality` dans une tâche

```json
"expected": {
  "quality": {
    "pylint_min_score": 10.0,
    "xenon_max_rank": "B",
    "files": ["models.py", "utils.py", "main.py"]
  }
}
