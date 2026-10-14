# Bloc 8 — Chantier 2 : ProjectAnalyzer

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 1h30
**Dépendances** : chantier 1

---

## Objectif

Créer `core/indexer/analyzer.py` : analyse AST d'un fichier Python
pour extraire fonctions, classes, imports et docstring module.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Utilise `ast` stdlib (pas tree-sitter) |
| 2 | Tolère les fichiers non-Python (retour vide) |
| 3 | Tolère les `SyntaxError` (retour vide + log warning) |
| 4 | Pas de résolution d'imports (juste extraction brute) |
| 5 | Structure de sortie : `FileAnalysis` (dataclass frozen) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/indexer/analyzer.py`**

Contenu :

- `FunctionInfo` : dataclass frozen
  - `name: str`, `lineno: int`, `args: tuple[str, ...]`,
    `returns: str | None`, `docstring: str | None`
- `ClassInfo` : dataclass frozen
  - `name: str`, `lineno: int`, `bases: tuple[str, ...]`,
    `methods: tuple[FunctionInfo, ...]`, `docstring: str | None`
- `ImportInfo` : dataclass frozen
  - `module: str`, `names: tuple[str, ...]`, `lineno: int`
- `FileAnalysis` : dataclass frozen
  - `path: str`, `module_doc: str | None`,
    `imports: tuple[ImportInfo, ...]`,
    `functions: tuple[FunctionInfo, ...]`,
    `classes: tuple[ClassInfo, ...]`
- `ProjectAnalyzer` :
  - `analyze_file(path: str, content: str) -> FileAnalysis | None`
  - `analyze_files(files: list[ScannedFile]) -> list[FileAnalysis]`
  - robuste aux erreurs

**`tests/core/indexer/test_analyzer.py`**

Tests :

- fichier simple : 1 fonction, 0 classe
- fichier avec classe + méthodes
- docstring module extrait
- imports `import x` et `from x import y`
- `SyntaxError` : retour `None`
- fichier non-Python : retour `None`
- signature de fonction avec args + type hints
- `FileAnalysis` immuable

### Fichiers à modifier

**`src/forgecode/core/indexer/__init__.py`**

- exporter `ProjectAnalyzer`, `FileAnalysis`,
  `FunctionInfo`, `ClassInfo`, `ImportInfo`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/indexer/scanner.py`
2. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(indexer): add ProjectAnalyzer (AST extraction)
```

---

## Critères de validation

- [ ] `analyzer.py` créé
- [ ] Extraction AST complète (imports, fonctions, classes)
- [ ] Robustesse `SyntaxError`
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
