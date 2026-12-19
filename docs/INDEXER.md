# Indexer — Bloc 8

> Compréhension automatique d'un projet Python : scan, extraction AST,
> graphe de dépendances, résumé markdown + JSON.

## 1. Vue d'ensemble

Le module `forgecode.core.indexer` fournit une vue d'ensemble
**déterministe** d'un projet Python (aucun LLM en v1) :

- quels fichiers sources existent (avec métadonnées)
- quelles fonctions, classes et imports contient chaque fichier
- qui importe qui (graphe inter-modules)
- un résumé agrégé, rendu en markdown (humain) et JSON (machine)

Le pipeline est linéaire et sans effet de bord :

```text
ProjectScanner → ProjectAnalyzer → DependencyMapper → ProjectSummary
    (scan)           (AST)              (graph)           (aggregate)
```

## 2. Architecture

```text
core/indexer/
├── __init__.py              # exports publics
├── scanner.py               # ProjectScanner, ScannedFile
├── analyzer.py              # ProjectAnalyzer, FileAnalysis, FunctionInfo, ClassInfo, ImportInfo
├── dependency_mapper.py     # DependencyMapper, DependencyGraph
└── project_summary.py       # ProjectSummary, build_project_summary, render_*
```

## 3. `ProjectScanner` — rôle et API

Wrapper fin au-dessus de `FileScanner` (bloc 6). Filtre les fichiers
selon `SUPPORTED_CODE_EXTENSIONS` et attache extension, taille et
langage. **Ne lit jamais le contenu.**

Exemple d'utilisation :

```python
from forgecode.core.indexer import ProjectScanner

for f in ProjectScanner("/path/to/project").scan():
    print(f.path, f.language, f.size_bytes)
```

- `ScannedFile` : dataclass **frozen**, champs `path`, `extension`,
  `size_bytes`, `language`.
- Hérite des exclusions de `FileScanner` : `.git`, `__pycache__`,
  `node_modules`, `.venv`, `build`, `tests`, `fixtures`, fichiers
  cachés, extensions binaires.
- La correspondance extension → langage est locale au module
  (`_EXT_TO_LANGUAGE`) car `constants.SUPPORTED_CODE_EXTENSIONS`
  est un tuple, pas un mapping.

## 4. `ProjectAnalyzer` — extraction AST

Utilise `ast` stdlib. Pour chaque fichier Python :

- docstring module
- imports (`import x`, `from x import y, z`)
- fonctions top-level (nom, ligne, args, type hints, docstring)
- classes top-level (nom, ligne, bases, méthodes, docstring)

`ImportInfo` porte un champ `level: int = 0` (miroir de
`ast.ImportFrom.level`) :

- `level=0` → import absolu (`import x`, `from x import y`)
- `level>0` → import relatif (`from . import x`, `from ..mod import y`)

Le champ est **préservé** même si `DependencyMapper` ignore les imports
relatifs en v1 (voir §8). Cette préservation permet la résolution
relative en bloc 9 sans re-parser le code source.

Exemple d'utilisation :

```python
from forgecode.core.indexer import ProjectAnalyzer

analysis = ProjectAnalyzer().analyze_file("pkg/core.py", open("pkg/core.py").read())
analysis.functions  # tuple[FunctionInfo, ...]
```

- Fichier non-Python → `None` (log `debug`, attendu).
- `SyntaxError` → `None` (log `warning`, anomalie).
- Ordre garanti : `lineno` croissant.

## 5. `DependencyMapper` — graphe inter-modules

Construit un `DependencyGraph` (frozen) à partir de `FileAnalysis` :

- `nodes` : tuple trié de chemins
- `edges` : tuple trié de paires `(source, cible)`
- `cycles` : tuple de cycles normalisés (rotation sur le plus petit
  chemin), triés

Résolution v1 :

- chaque fichier est enregistré sous **toutes** ses suffixes pointées
  (`src/pkg/mod.py` → `mod`, `pkg.mod`, `src.pkg.mod`), ce qui couvre
  les layouts `src/` et les imports absolus `forgecode.*`
- imports relatifs (`from . import x`) ignorés — `ImportInfo.level > 0`
- imports non résolus ignorés (pas d'edge)
- **noms stdlib exclus** : `import logging`, `import json`, etc. ne
  matchent jamais un fichier du projet portant le même nom
  (`sys.stdlib_module_names`)
- **pas de fallback** `from X import y → y.py` : un import `from X
  import main` ne crée pas d'edge vers `main.py` si `X.main` n'est pas
  un module du projet

Détection de cycles par DFS (trois couleurs). Cycles signalés mais
**non bloquants**.

## 6. `build_project_summary` — pipeline complet

Exemple :

```python
from forgecode.core.indexer import (
    build_project_summary,
    render_markdown,
    render_json,
)

summary = build_project_summary("/path/to/project")
print(render_markdown(summary))

with open("summary.json", "w") as fh:
    fh.write(render_json(summary))
```

`ProjectSummary` (frozen) contient :

| Champ | Type | Note |
|---|---|---|
| `root` | `str` | chemin fourni |
| `file_count` | `int` | fichiers code scannés |
| `languages` | `dict[str, int]` | comptage par langage |
| `entry_points` | `tuple[str, ...]` | heuristique convention |
| `dependencies_internal` | `DependencyGraph` | via `DependencyMapper` |
| `dependencies_external` | `dict[str, str]` | vide en v1 (voir §8) |
| `top_classes` | `tuple[str, ...]` | alpha, dédupliqué, cap 20 |
| `top_functions` | `tuple[str, ...]` | idem |

**Heuristique `entry_points` (v1)** : basename ∈ `{main.py,
__main__.py, app.py, cli.py}`. Aucune I/O de contenu.

**`dependencies_external`** : rempli par `build_project_summary_async` si
un `deps_provider` est fourni. Le tool `project_summary` injecte par défaut
`AnalyzeDependenciesTool`. La version sync laisse le champ vide (compat).

### 6.1 `build_project_summary_with_analyses`

Variante de `build_project_summary` qui retourne **aussi** les
`FileAnalysis` (une seule passe scan + AST + graph). Utilisée par
la Repo Map pour éviter un second scan.

```python
from forgecode.core.indexer import build_project_summary_with_analyses

summary, analyses = build_project_summary_with_analyses(root)
# summary  : ProjectSummary (identique à build_project_summary)
# analyses : list[FileAnalysis] (chemins root-relative)
```

**Implémentation** : factorisée via `_build_summary_and_analyses(root)`
qui fait le travail ; `build_project_summary` délègue et jette les
analyses, `build_project_summary_with_analyses` retourne les deux.

**Contrat** :

- Le `ProjectSummary` retourné est **identique** (mêmes champs, mêmes
  valeurs) à celui de `build_project_summary(root)`.
- Les `FileAnalysis` sont en **chemins relatifs** (même contrat que le
  summary et le graphe).
- Une seule passe scan + AST + `DependencyMapper.build`.
- **Rétro-compat** : `build_project_summary` garde sa signature et son
  comportement exact.

**Consommateurs** :

- `AutonomousPlanner.plan()` : utilise `build_project_summary_with_analyses`
  pour construire à la fois le `PROJECT_SUMMARY` (markdown) et la
  Repo Map (via `core/planning/repo_map_helper.py`).
- `RepoMapBuilder` (voir `docs/REPO_MAP.md`) : utilise la même approche
  (scan + AST + graph en une passe).

## 7. Exemples d'usage

### CLI-like

```python
import sys
from forgecode.core.indexer import build_project_summary, render_markdown

root = sys.argv[1] if len(sys.argv) > 1 else "."
print(render_markdown(build_project_summary(root)))
```

### Intégration dans un outil

```python
from forgecode.core.indexer import build_project_summary

summary = build_project_summary(workspace)
if summary.dependencies_internal.cycles:
    raise RuntimeError(
        f"{len(summary.dependencies_internal.cycles)} cycle(s) detected"
    )
```

### Repo Map (une seule passe)

```python
from forgecode.core.indexer import build_project_summary_with_analyses
from forgecode.core.repo_map import (
    build_repo_map_graph,
    pagerank,
    select_symbols,
    render_text,
)

summary, analyses = build_project_summary_with_analyses(workspace)
graph = build_repo_map_graph(analyses, summary.dependencies_internal)
scores = pagerank(graph.nodes, graph.import_edges())
repo_map = select_symbols(summary.root, graph, scores)
print(render_text(repo_map))
```

Voir `docs/REPO_MAP.md` pour les détails.

## 8. Limites et pistes futures

### Limites v1 (documentées, assumées)

1. **Python only** pour l'AST. Les fichiers `.ts`, `.rs`, etc. sont
   listés par `ProjectScanner` mais pas analysés.
2. **Résolution naïve** des imports. Les `__init__.py` ne sont pas
   spécial-cased. Les imports relatifs (`level > 0`) sont ignorés par
   `DependencyMapper` — leur `level` est néanmoins préservé dans
   `ImportInfo` pour permettre la résolution en bloc 9. Les noms
   stdlib sont exclus de l'index ; le fallback `from X import y →
   y.py` a été retiré (trop de faux positifs sur les noms courants).
3. **`dependencies_external` vide dans `build_project_summary` (sync).**
   `build_project_summary_async` accepte un `deps_provider` optionnel ;
   le tool `ProjectSummaryTool` l'utilise pour câbler
   `AnalyzeDependenciesTool`. La version sync garde `{}` pour ne pas
   coupler `core.indexer` aux `tools.*`.
4. **`entry_points` heuristique** basée sur des noms conventionnels.
   Un fichier exécutable nommé `serve.py` ne sera pas détecté.
5. **`analyze_files` suppose des chemins résolvables depuis le CWD.**
   `build_project_summary` contourne en absolutisant puis relativisant
   les chemins avant/après analyse.
6. **Cap `_TOP_CAP = 20`** sur `top_classes` / `top_functions`.

### `project_summary` vs `summarize_project` vs `repo_map`

Trois tools « project » coexistent et sont **complémentaires** :

| Tool | Répond à | Sortie | Multi-langage | Coût |
|---|---|---|---|---|
| `summarize_project` | « Quels fichiers existent ? » | Inventaire brut (path, ext, lignes, taille) | ✅ (28 exts) | O(N) I/O |
| `project_summary` | « Comment le projet est-il structuré ? » | Graphe imports + cycles + entry points + top symbols | ❌ (Python) | O(N) I/O + AST |
| `repo_map` | « Quels fichiers sont centraux, et quels symboles ? » | Vue compacte pondérée par PageRank, budget tokens | ❌ (Python) | O(N) I/O + AST |

L'agent doit choisir selon la question :

- *« liste les fichiers du projet »* → `summarize_project`
- *« y a-t-il des cycles d'imports ? »* → `project_summary`
- *« quels sont les fichiers les plus importants ? »* → `repo_map`
- *« quelles sont mes dépendances externes ? »* → `project_summary` (via `dependencies_external`) ou `analyze_dependencies` (brut)

Aucun doublon fonctionnel : les trois peuvent être appelés dans la même
session sans redondance de sortie.

### Pistes futures (bloc 9+)

- câbler `AnalyzeDependenciesTool` pour `dependencies_external`
- résolution d'imports relative + `__init__.py`
- support tree-sitter pour le multi-langage (voir `docs/REPO_MAP.md` §9)
- détection de layering (cycles vs architecture cible)
- sortie au format `mermaid` en plus du markdown
