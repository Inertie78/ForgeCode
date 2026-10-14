# Bloc 8 — Chantier 4 : ProjectSummary + doc

**Statut** : à démarrer (après chantier 3)
**Durée estimée** : 1h
**Dépendances** : chantiers 1, 2, 3

---

## Objectif

Créer `core/indexer/project_summary.py` : agrège scanner,
analyzer et dependency mapper en un résumé de projet
(markdown + JSON). Produire `docs/INDEXER.md`.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Sortie markdown pour humain, JSON pour machine |
| 2 | Utilise `AnalyzeDependenciesTool` pour les dépendances externes |
| 3 | Structure : `ProjectSummary` (dataclass frozen) |
| 4 | Pas de LLM en v1 (déterministe) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/indexer/project_summary.py`**

Contenu :

- `ProjectSummary` : dataclass frozen
  - `root: str`
  - `file_count: int`
  - `languages: dict[str, int]`
  - `entry_points: tuple[str, ...]`
  - `dependencies_internal: DependencyGraph`
  - `dependencies_external: dict[str, str]`
  - `top_classes: tuple[str, ...]`
  - `top_functions: tuple[str, ...]`
- `build_project_summary(root: str) -> ProjectSummary`
- `render_markdown(summary: ProjectSummary) -> str`
- `render_json(summary: ProjectSummary) -> str`

**`tests/core/indexer/test_project_summary.py`**

Tests :

- projet vide : summary cohérent
- projet simple : summary contient les bons comptes
- `render_markdown` produit un markdown valide
- `render_json` produit un JSON valide
- `ProjectSummary` immuable

### Fichiers à modifier

**`src/forgecode/core/indexer/__init__.py`**

- exporter `ProjectSummary`, `build_project_summary`,
  `render_markdown`, `render_json`

### Fichiers à créer

**`docs/INDEXER.md`**

Sections :

1. Vue d'ensemble
2. Architecture (`scanner`, `analyzer`, `dependency_mapper`,
   `project_summary`)
3. `ProjectScanner` : rôle et API
4. `ProjectAnalyzer` : extraction AST
5. `DependencyMapper` : graphe inter-modules
6. `build_project_summary` : pipeline complet
7. Exemples d'usage
8. Limites et pistes futures

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/indexer/scanner.py`
2. `src/forgecode/core/indexer/analyzer.py`
3. `src/forgecode/core/indexer/dependency_mapper.py`
4. `src/forgecode/tools/project/analyze_dependencies/tool.py`
5. `docs/ROADMAP.md`

---

## Commit cible

```
feat(indexer): add ProjectSummary + INDEXER.md, close bloc 8
```

---

## Critères de validation

- [ ] `project_summary.py` créé
- [ ] `docs/INDEXER.md` complet
- [ ] `docs/ROADMAP.md` mis à jour (bloc 8 terminé)
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
