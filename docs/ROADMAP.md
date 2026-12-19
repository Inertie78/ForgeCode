# Repo Map — Bloc 35

> Vue d'ensemble compacte d'un projet Python, pondérée par centralité
> (PageRank sur les imports), packée dans un budget de tokens.

**Statut** : implémenté (2026-12-19).
**Auteur** : inertie.
**Périmètre** : `src/forgecode/core/repo_map/` + intégration planner.

---

## 1. Vue d'ensemble

La Repo Map est un **contexte projet** injecté dans le prompt du
planificateur autonome. Elle répond à la question « quels fichiers
sont les plus importants, et quels symboles y trouver ? » — sans
avoir à lire le code.

Contrairement au `ProjectSummary` (vue déterministe exhaustive) et
au `ContextManager` (sélection par requête), la Repo Map est :

- **Query-agnostique** : elle ne dépend pas d'une requête utilisateur
- **Pondérée par centralité** : PageRank sur le graphe d'imports
- **Budgétée en tokens** : 2000 par défaut, aligné sur `ContextManager`
- **Prompt-ready** : format texte compact, style aider

Pipeline :

```text
ProjectScanner → ProjectAnalyzer → DependencyMapper
    → build_repo_map_graph → pagerank → select_symbols
    → render_text → prompt LLM
```

Une seule passe scan + AST : le builder réutilise les `FileAnalysis`
déjà calculés par `build_project_summary_with_analyses` (voir
`docs/INDEXER.md` §6.1).

---

## 2. Architecture

```text
core/repo_map/
├── __init__.py          # exports publics
├── models.py            # SymbolNode, RepoMapEdge, CallRef (frozen)
├── call_extractor.py    # CallExtractor : extraction ast.Call
├── graph.py             # RepoMapGraph + build_repo_map_graph
├── pagerank.py          # pagerank() — power iteration maison
├── budget.py            # RepoMap + select_symbols (TokenBudget)
├── renderer.py          # render_text + render_json
└── builder.py           # RepoMapBuilder (sync + async, fail-safe)
```

| Module | Lignes | Rôle |
|---|---|---|
| `models.py` | ~83 | Dataclasses frozen (immuables) |
| `call_extractor.py` | ~163 | Extraction des `ast.Call` (builtins exclus) |
| `graph.py` | ~239 | Fusion imports + calls (résolution naïve) |
| `pagerank.py` | ~165 | Power iteration (~30 lignes utiles) |
| `budget.py` | ~247 | Sélection par budget tokens + manifeste `RepoMap` |
| `renderer.py` | ~108 | Rendu texte (aider-style) + JSON |
| `builder.py` | ~163 | Orchestration (une seule passe, fail-safe) |

**Total** : ~1225 lignes (code + docstrings), 71 tests dédiés.

---

## 3. Modèles

### `SymbolNode` (frozen)

Un symbole extrait du projet.

| Champ | Type | Note |
|---|---|---|
| `file` | `str` | Chemin relatif POSIX |
| `name` | `str` | Qualifié (`fn`, `Cls`, `Cls.method`) |
| `kind` | `Literal["function", "class", "method"]` | |
| `lineno` | `int` | Ligne (1-indexé, depuis `ast`) |
| `signature` | `str` | Tronquée à 80 chars (`MAX_SIGNATURE_LEN`) |

### `RepoMapEdge` (frozen)

Une arête du graphe.

| Champ | Type | Note |
|---|---|---|
| `source` | `str` | Fichier source |
| `target` | `str` | Fichier cible |
| `kind` | `Literal["import", "call"]` | `import` = signal primaire ; `call` = signal secondaire |

### `CallRef` (frozen)

Une référence d'appel (avant résolution).

| Champ | Type |
|---|---|
| `caller_file` | `str` |
| `caller_name` | `str` (qualifié) |
| `callee_name` | `str` (dernier segment) |
| `lineno` | `int` |

### `RepoMap` (frozen)

La vue finale avec manifeste complet.

| Champ | Type | Note |
|---|---|---|
| `root` | `str` | Racine du projet |
| `tokens_budget` | `int` | Budget effectif (`TokenBudget.effective`) |
| `tokens_used` | `int` | Invariant : `<= tokens_budget` |
| `files_total` | `int` | Total dans le graphe |
| `files_included` | `tuple[str, ...]` | |
| `files_dropped` | `tuple[str, ...]` | Invariant : `included ∪ dropped = total` |
| `symbols` | `tuple[SymbolNode, ...]` | Triés : fichier (par PageRank) puis lineno |
| `pagerank_scores` | `tuple[tuple[str, float], ...]` | Trié (path asc) |
| `cycles` | `tuple[tuple[str, ...], ...]` | Cycles d'imports |

Méthode : `score_of(path) -> float` (0.0 si absent).

---

## 4. Pipeline détaillé

### 4.1 Extraction des symboles (`graph.py`)

À partir des `FileAnalysis` :

- `FunctionInfo` → `SymbolNode(kind="function")`
- `ClassInfo` → `SymbolNode(kind="class")`
- `ClassInfo.methods` → `SymbolNode(kind="method")`, nom qualifié `Cls.method`

Signature rendue : `def fn(x, y) -> int` (ou `def fn(x, y)` sans retour).
Tri par `lineno` croissant.

### 4.2 Extraction des appels (`call_extractor.py`)

Re-parse le source (n'enrichit pas `FileAnalysis` — contrat public).
Walk l'AST, pour chaque `FunctionDef`/`AsyncFunctionDef` :

- Collecte les `ast.Call`
- Résolution naïve : `node.func` → nom simple (`foo()`) ou dernier
  segment d'un `Attribute` (`obj.bar()` → `bar`)
- **Builtins exclus** (`print`, `len`, etc., via `builtins`)
- Appels hors fonction (niveau module) : ignorés
- Appel d'un appel (`get_fn()()`) : le `call` externe ignoré

Ordre déterministe : `(lineno, caller_name, callee_name)`.

### 4.3 Graphe (`graph.py`)

`build_repo_map_graph(analyses, dep_graph) -> RepoMapGraph` :

- **Edges import** : depuis `DependencyGraph` (déjà calculé, résolution testée)
- **Edges call** : résolution naïve des `CallRef` contre un index
  `{nom_simple → set[fichiers]}` :
  - nom unique → edge `call` (si fichier différent du caller)
  - nom ambigu (plusieurs fichiers) → ignoré
  - nom inconnu → ignoré
- **Nœuds** : union des fichiers analysés + nœuds du `DependencyGraph`
- **Cycles** : préservés depuis `DependencyGraph`

Le call graph est un **signal secondaire** (départage), pas primaire :
il ne participe pas au PageRank (voir §4.4).

### 4.4 PageRank (`pagerank.py`)

Power iteration classique (Page & Brin, 1998) :

```text
PR(n) = (1 - d) / N + d * Σ_{m ∈ in(n)} PR(m) / outdeg(m)
```

- **Damping** : `d = 0.85` (défaut)
- **Convergence** : `max_iter = 100`, `tol = 1e-6` (norme L1)
- **Dangling nodes** (sans successeur) : redistribuent leur score
  uniformément à tous les nœuds
- **Auto-boucles** et edges vers nœuds inconnus : ignorés
- **Tie-break** : sortie triée `(score desc, node asc)` — même invariant
  que les `FileRanker` existants
- **Somme des scores = 1.0** (invariant garanti)

**Zéro dépendance** (pas de networkx) : ~30 lignes utiles, testable,
déterministe.

### 4.5 Budget + sélection (`budget.py`)

`select_symbols(root, graph, pagerank_scores, budget_tokens, estimator)` :

1. Trier les fichiers par PageRank desc (tie-break : path asc)
2. Pour chaque fichier, estimer le coût tokens de son rendu
3. Si ça tient dans le budget restant → inclure, sinon → drop (tracké)
4. Retourner `RepoMap` frozen avec manifeste complet

**Estimateur** : `core/context/tokenizer.py` (`TokenBudget` +
`get_default_estimator` → cascade Tiktoken → Heuristic). **Pas de
nouvelle dépendance**.

**Budget défaut** : `DEFAULT_BUDGET_TOKENS = 2000`, aligné sur
`ContextManager` (effective = 2088 avec `context_ratio=0.6` +
`safety_margin=0.15`).

**Invariants** :

- `tokens_used <= tokens_budget`
- `files_included ∩ files_dropped = ∅`
- `files_included ∪ files_dropped = files_total`

### 4.6 Builder (`builder.py`)

`RepoMapBuilder(root, budget_tokens=2000)` :

- `build() -> RepoMap` (sync)
- `build_async() -> RepoMap` (via `asyncio.to_thread`, ne bloque pas l'event loop)

**Une seule passe** : `ProjectScanner` → `ProjectAnalyzer` →
`DependencyMapper` (via les `FileAnalysis` absolutisés puis relativisés).

**Fail-safe** : toute exception I/O est loggée (warning) et le builder
retourne une `RepoMap` vide. **Il ne lève jamais** — contrat pour
l'appelant (tool, CLI, planner) qui veut une dégradation gracieuse.

---

## 5. Format de rendu

### 5.1 `render_text` (défaut, prompt-ready LLM)

Format aider-style compact :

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

**Règles** :

| Règle | Détail |
|---|---|
| Header | `# Repo Map (<root>) — <N> files, <used>/<budget> tokens` |
| Une ligne par fichier | `path  [score]` (score 3 décimales) |
| Indentation | 2 espaces (top-level), 4 espaces (méthode) |
| `# internal` | Si le nom simple commence par `_` |
| Troncature | Signature > 80 chars → `...` |
| Fin | Nouvelle ligne finale |

### 5.2 `render_json` (debug, replay)

`dataclasses.asdict` + `json.dumps(indent=2, sort_keys=True, default=list)`.
Déterministe (mêmes entrées → même sortie).

---

## 6. Intégration planner

### 6.1 Paramètres

`AutonomousPlanner.__init__` :

| Param | Défaut | Description |
|---|---|---|
| `repo_map_enabled` | `True` | Injecte la Repo Map dans le prompt |
| `repo_map_budget` | `2000` | Budget tokens de la Repo Map |

**Keyword-only** (après `*`). Défauts → tests existants inchangés.

### 6.2 Flux dans `plan()`

```python
summary, analyses = build_project_summary_with_analyses(str(workspace))
repo_map_text = (
    self._build_repo_map_text(analyses, summary)
    if self._repo_map_enabled
    else ""
)
prompt = await self._build_prompt(objective, summary, repo_map_text)
```

`_build_repo_map_text` délègue à `core/planning/repo_map_helper.py` :

```python
def build_repo_map_text(analyses, summary, *, budget_tokens=2000) -> str:
    # fail-safe : try/except, retourne "" en cas d'erreur
    graph = build_repo_map_graph(analyses, summary.dependencies_internal)
    scores = pagerank(graph.nodes, graph.import_edges())
    repo_map = select_symbols(summary.root, graph, scores,
                              budget_tokens=budget_tokens)
    return render_text(repo_map)
```

### 6.3 Concaténation au prompt

Dans `_build_prompt(objective, summary, repo_map_text="")` :

```python
project_summary = render_markdown(summary)
if repo_map_text:
    project_summary = f"{project_summary}\n\n{repo_map_text}"
```

**Pas de nouveau placeholder** dans le template de prompt (fichier
externe). La Repo Map est concaténée au bloc `PROJECT_SUMMARY`.

**Raisons** :

- Zéro modification du template (ressource déployée)
- Le LLM voit les deux blocs à la suite, même section sémantique
- Le `ProjectSummary` reste intact (rétro-compat)
- Budget Repo Map **séparé** du budget global

### 6.4 Fail-safe

Si la Repo Map crashe (exception dans `build_repo_map_text`), le
warning est loggé et `repo_map_text = ""`. Le plan continue sans.
**Comportement testé** (`test_plan_repo_map_fail_safe`).

---

## 7. Outillage

### 7.1 Tool agent `repo_map`

`tools/project/repo_map/tool.py` — calqué sur `ProjectSummaryTool`.

**Params** :

| Param | Défaut | Description |
|---|---|---|
| `root` | `"workspace"` | Racine du projet |
| `format` | `"text"` | `"text"` (LLM-ready) ou `"json"` (debug) |
| `budget_tokens` | `2000` | Budget en tokens (entier positif) |

**Retour** : `ToolResult(success, output, metadata)` avec
`metadata = {root, format, files_included, files_dropped, tokens_used, tokens_budget}`.

**Validation** : format invalide → `ToolResult(success=False, error=...)`.
Budget <= 0 ou non-entier → idem. Root inexistante → idem.

### 7.2 CLI `forge repo-map`

`commands/specs/repo_map.py` + `commands/handlers/repo_map.py`.

```bash
forge repo-map                          # texte (prompt-ready LLM)
forge repo-map --format json            # JSON (debug, replay)
forge repo-map --budget 4000            # budget tokens
forge repo-map /path/to/project         # racine explicite
forge repo-map --output /tmp/rm.txt     # dans un fichier
```

| Option | Défaut | Description |
|---|---|---|
| `[root]` | `.` | Racine du projet (positionnel) |
| `--format`, `-f` | `text` | `text` (LLM-ready) ou `json` (debug) |
| `--budget`, `-b` | `2000` | Budget en tokens |
| `--output`, `-o` | `None` | Fichier de sortie |

Voir `docs/CLI.md` §`forge repo-map` pour la référence complète.

---

## 8. Limites v1 (documentées, assumées)

1. **Python only** pour l'AST. Les fichiers `.ts`, `.rs`, etc. sont
   listés par `ProjectScanner` mais pas analysés. Migration tree-sitter
   = chantier séparé (voir §9).

2. **Call graph secondaire**. La résolution des `CallRef` est naïve
   (`ast.Call` → dernier segment). Les homonymes sont ignorés (pas
   de faux positif). Le call graph ne participe **pas** au PageRank
   (signal fiable = imports uniquement) ; il sert de départage et
   sera utilisé pour le tri local des symboles en v2.

3. **Pas de cache**. La Repo Map est recalculée à chaque appel
   (~1-2s sur 752 fichiers). Mesure d'abord, optimise ensuite :
   cache mtime = v2 si mesuré gênant.

4. **Résolution naïve des imports**. Héritée de `DependencyMapper` :
   imports relatifs ignorés (`level > 0`), `__init__.py` non
   spécial-cased. Voir `docs/INDEXER.md` §8.

5. **Pas de docstrings dans le rendu**. Coût tokens (~5-15 par
   docstring × N symboles) pour un gain de signal faible. Les
   signatures (noms + args + retour) sont le signal utile.

6. **`MAX_SIGNATURE_LEN = 80`**. Troncature avec `...`. Constante
   ajustable dans `budget.py`.

7. **Top-N non paramétrable**. La sélection est purement pilotée par
   le budget tokens (pas de `max_files`). Ajoutable en v2 si besoin.

---

## 9. Pistes futures

- **Cache mtime** : `{root → (mtime_max, RepoMap)}` pour éviter les
  rebuilds inutiles (si mesuré lent sur gros projets).
- **Support tree-sitter** : multi-langage (TypeScript, Rust, Go).
  `tree-sitter>=0.23` est déjà dans `pyproject.toml` (inutilisé
  actuellement — voir `docs/INDEXER.md` §8).
- **Call graph comme signal primaire** (v2) : PageRank pondéré
  (imports = poids 1.0, calls = poids 0.3 ?) à benchmarker.
- **Tri local des symboles par centralité** : actuellement, les
  symboles d'un fichier sont dans l'ordre source (`lineno` asc). En
  v2, trier par (in-degree call, lineno).
- **Multi-root / monorepo** : accepter plusieurs racines, pondérer
  par sous-projet.
- **Rendu `mermaid`** : graphe visuel en plus du markdown.
- **Détection de layering** : cycles vs architecture cible (réutiliser
  `DependencyGraph.cycles`).

---

## 10. Benchmark

### 10.1 Protocole (offline, reproductible)

**Objectif** : valider que la Repo Map produit un contexte
**pertinent** (fichiers chauds inclus) et **borné** (budget
respecté), sans LLM, sans réseau.

**Script** : `scripts/bench_repo_map.py`.

**Métriques** :

| Métrique | Description |
|---|---|
| `build_time_ms` | Temps de `RepoMapBuilder.build()` |
| `tokens_used` / `tokens_budget` | Occupation du budget |
| `files_included` / `files_total` | Taux d'inclusion |
| `hot_overlap@k` | Recouvrement avec les fichiers modifiés dans les K derniers commits Git |
| `symbols_included` | Nombre de symboles rendus |

**Procédure** :

1. `git log --name-only -10` → liste des fichiers chauds (derniers 10 commits)
2. `RepoMapBuilder(repo_root).build()` → Repo Map
3. Calculer `hot_overlap = |included ∩ hot| / |hot|`
4. Répéter pour budgets `500`, `1000`, `2000`, `4000`

**Sortie** : tableau Markdown (stdout), ex. :

| Budget | Tokens | Fichiers | Overlap@10 | Temps (ms) |
|---|---|---|---|---|
| 500 | 487/500 | 12/752 | 0.80 | 1342 |
| 1000 | 982/1000 | 28/752 | 0.90 | 1387 |
| 2000 | 1987/2000 | 47/752 | 1.00 | 1415 |
| 4000 | 3956/4000 | 89/752 | 1.00 | 1498 |

**Interprétation** : un `hot_overlap@10` élevé signifie que les
fichiers récemment modifiés (donc probablement pertinents pour la
tâche) sont bien inclus. `1.00` = tous les fichiers chauds sont dans
la Repo Map.

### 10.2 Benchmark LLM (protocole, non exécuté)

Pour mesurer le **gain réel** sur une tâche agentique (SWE-bench-like),
il faut un harness LLM (Docker, clones, tokens). Le projet n'a **pas**
de harness SWE-bench intégré. **Protocole à implémenter** (session dédiée) :

1. **Dataset** : 10-20 tâches issues de l'historique Git (issues
   fermées, PRs mergées) avec leurs diffs comme ground truth.
2. **Conditions** : (a) baseline sans Repo Map, (b) avec Repo Map
   (budget 2000), (c) avec Repo Map (budget 4000).
3. **Métrique** : taux de réussite (tests passent + diff sémantiquement
   correct), temps, tokens consommés.
4. **Répétitions** : 3 runs par (tâche, condition), médiane.
5. **Coût** : ~3 × 20 × 3 = 180 runs LLM. À planifier (heures × tokens).

**Ce qu'on peut déjà dire** (sans exécuter) : la Repo Map apporte le
même type de signal que ce qui a fait +12.5% de précision à Cursor et
26.3% SWE-bench à Aider (repo map + edits ciblés). Le protocole
ci-dessus mesurerait le gain **spécifique** à ForgeCode.

---

## 11. Références

- Page, Brin, *The Anatomy of a Large-Scale Hypertextual Web Search
  Engine* (WWW 1998) — PageRank.
- Aider, *repo map* (2024) — inspiration du format compact.
- Cursor, *codebase indexing* (2024) — centralité pour la sélection.
- `docs/CONTEXT.md` — `TokenBudget`, `ContextManager`, ranking.
- `docs/INDEXER.md` — `ProjectAnalyzer`, `DependencyMapper`,
  `build_project_summary_with_analyses`.
- `docs/CLI.md` — `forge repo-map`.

---

## 12. Questions ouvertes

- **Budget optimal** : 2000 est aligné sur `ContextManager`, mais
  est-ce le bon défaut pour la Repo Map ? À mesurer avec le
  benchmark LLM (§10.2).
- **Cache mtime** : à implémenter si `build_time_ms > 5000` sur
  gros projet. Mesurer d'abord.
- **Call graph primaire** : à benchmarker (PageRank pondéré) —
  risque de bruit, gain de précision marginal ?
- **Multi-langage** : tree-sitter pour TypeScript/Rust/Go. Chantier
  séparé (migration `DependencyMapper` aussi).

---

## Session 2026-12-19 — Repo Map (bloc 35)

### Feature : Repo Map (bloc 35) — ✅ TERMINÉ

**Objectif** : vue d'ensemble compacte du projet, pondérée par
centralité (PageRank sur les imports), packée dans un budget de
tokens (2000 par défaut). Injectée dans le prompt du planificateur
autonome (`AutonomousPlanner`).

**Inspiration** : Aider (26.3% SWE-bench), Cursor (+12.5% précision) —
repo map + edits ciblés.

**Commits** : `d591693` → `8449ed8` (6 commits atomiques)

| Étape | Contenu | Commit |
|---|---|---|
| 1 | Modèles (`SymbolNode`, `RepoMapEdge`, `CallRef`) + `CallExtractor` | `d591693` |
| 2 | `RepoMapGraph` + `pagerank()` maison | `77793f7` |
| 3 | `RepoMap` (manifeste) + `select_symbols` + `render_text`/`render_json` | `9d6aad2` |
| 4a | `RepoMapBuilder` + tool `repo_map` + CLI `forge repo-map` | `6e17e4f` |
| 4b | `build_project_summary_with_analyses` (une passe) | `32c65d0` |
| 4c | Intégration `AutonomousPlanner` + refactor (dead code, targeting) | `8449ed8` |

**Métriques** :

- **~1225 lignes** de code (8 modules dans `core/repo_map/`)
- **+90 tests** (repo_map 71 + planning 19), 3808 régression
- **Qualité** : Pyright 0, Pylint 10/10, Xenon B
- `autonomous_planner.py` : 729 → 470 lignes (**< 500** ✅)
- 2 modules extraits (`plan_targeting.py`, `repo_map_helper.py`)
- 130 lignes de dead code supprimées

**Fichiers créés** :

- `core/repo_map/` (8 fichiers : models, call_extractor, graph,
  pagerank, budget, renderer, builder, __init__)
- `core/planning/repo_map_helper.py` (~50 lignes)
- `core/planning/plan_targeting.py` (163 lignes, extrait du planner)
- `tools/project/repo_map/` (tool agent)
- `commands/handlers/repo_map.py` + `commands/specs/repo_map.py`
- **6 fichiers de tests** (repo_map 71 + planning 19)

**Fichiers modifiés** :

- `core/indexer/project_summary.py` (+ `build_project_summary_with_analyses`)
- `core/indexer/__init__.py` (export)
- `core/planning/autonomous_planner.py` (intégration + refactor)
- `tools/project/__init__.py`, `tools/__init__.py` (export tool)
- `commands/__init__.py` (enregistrement commande)
- `tests/core/planning/test_autonomous_planner_target_files.py` (migration `target_files`)

**Limites v1** (documentées dans `docs/REPO_MAP.md` §8) :

- Python only pour l'AST
- Call graph secondaire (pas dans PageRank)
- Pas de cache (rebuild à chaque appel, ~1-2s sur 752 fichiers)
- Résolution naïve des imports (héritée de `DependencyMapper`)
- Pas de docstrings dans le rendu
- `MAX_SIGNATURE_LEN = 80`

**Documentation** :

- `docs/REPO_MAP.md` (nouveau — architecture, format, limites,
  benchmark, protocole LLM)
- `docs/INDEXER.md` (mis à jour — `build_project_summary_with_analyses`,
  tableau comparatif 3 tools)
- `docs/CLI.md` (mis à jour — `forge repo-map`)
- `docs/ROADMAP.md` (ce bloc)

**Prochaine étape** : benchmark LLM (protocole dans `docs/REPO_MAP.md` §10.2)
pour mesurer le gain réel, ou une autre feature de la Vague C.
