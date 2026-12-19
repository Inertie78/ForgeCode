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

    ProjectScanner → ProjectAnalyzer → DependencyMapper
        → build_repo_map_graph → pagerank → select_symbols
        → render_text → prompt LLM

Une seule passe scan + AST : le builder réutilise les `FileAnalysis`
déjà calculés par `build_project_summary_with_analyses` (voir
`docs/INDEXER.md` §6).

---

## 2. Architecture

    core/repo_map/
    ├── __init__.py          # exports publics
    ├── models.py            # SymbolNode, RepoMapEdge, CallRef (frozen)
    ├── call_extractor.py    # CallExtractor : extraction ast.Call
    ├── graph.py             # RepoMapGraph + build_repo_map_graph
    ├── pagerank.py          # pagerank() — power iteration maison
    ├── budget.py            # RepoMap + select_symbols (TokenBudget)
    ├── renderer.py          # render_text + render_json
    └── builder.py           # RepoMapBuilder (sync + async, fail-safe)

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

    PR(n) = (1 - d) / N + d * Σ_{m ∈ in(n)} PR(m) / outdeg(m)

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

Repo Map (.) — 47 files, 1987/2000 tokens
src/forgecode/core/context/context_manager.py [0.042]
class ContextManager
def build_context(query: str) -> list[dict]
def init(workspace_root, max_tokens=4096, ...)
def _resolve_ranker(...) # internal

src/forgecode/core/indexer/analyzer.py [0.038]
class ProjectAnalyzer
def analyze_file(path: str, content: str) -> FileAnalysis | None
