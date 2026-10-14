# Bloc 8 — Chantier 3 : DependencyMapper

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 1h30
**Dépendances** : chantier 2

---

## Objectif

Créer `core/indexer/dependency_mapper.py` : graphe de dépendances
inter-modules Python (qui importe qui), à partir des `FileAnalysis`.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Résolution naïve : match sur nom de module (`foo.py` ↔ `foo`) |
| 2 | Pas de résolution des `__init__.py` (complexité inutile) |
| 3 | Pas de gestion des imports relatifs (`from . import x`) en v1 |
| 4 | Structure : `DependencyGraph` (dataclass frozen) |
| 5 | Détection de cycles : signalée mais pas bloquante |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/indexer/dependency_mapper.py`**

Contenu :

- `DependencyGraph` : dataclass frozen
  - `nodes: tuple[str, ...]` (chemins relatifs)
  - `edges: tuple[tuple[str, str], ...]` (source, cible)
  - `cycles: tuple[tuple[str, ...], ...]`
- `DependencyMapper` :
  - `build(analyses: list[FileAnalysis]) -> DependencyGraph`
  - construit l'index nom_module → chemin
  - pour chaque import, résout la cible si trouvée
  - détecte les cycles via DFS

**`tests/core/indexer/test_dependency_mapper.py`**

Tests :

- 2 fichiers, 1 import : 1 edge
- 3 fichiers en chaîne : graphe linéaire
- cycle A → B → A : cycle détecté
- import non résolu : ignoré (pas d'edge)
- projet vide : graphe vide
- `DependencyGraph` immuable

### Fichiers à modifier

**`src/forgecode/core/indexer/__init__.py`**

- exporter `DependencyMapper`, `DependencyGraph`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/indexer/analyzer.py`
2. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(indexer): add DependencyMapper (inter-module graph)
```

---

## Critères de validation

- [ ] `dependency_mapper.py` créé
- [ ] Détection de cycles fonctionnelle
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
