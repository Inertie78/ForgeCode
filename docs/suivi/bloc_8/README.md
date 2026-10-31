# Bloc 8 — Indexer

**Statut** : ✅ terminé
**Objectif** : compréhension automatique d'un projet Python
**Durée estimée** : 5h (4 chantiers)
**Dépendances** : blocs 1–7

---

## Contexte

ForgeCode sait lire des fichiers (bloc 6) et se souvenir (bloc 7).
Il ne sait pas encore produire une vue d'ensemble d'un projet :

- structure et layering
- dépendances inter-modules
- points d'entrée
- stack technique

Ce bloc ajoute un module d'indexation qui réutilise l'existant
(`FileScanner`, `find_symbol`, `code_mapper`, `analyze_dependencies`)
et produit un résumé markdown actionnable.

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | `ast` stdlib (pas tree-sitter) | Pas de dépendance C, cohérent avec l'existant |
| 2 | Réutiliser `FileScanner`, `find_symbol`, `code_mapper` | Éviter la duplication |
| 3 | Analyse Python-first | Le projet cible Python |
| 4 | Sortie : markdown + JSON | Markdown pour humain, JSON pour machine |
| 5 | Pas de dépendance externe ajoutée | Utilise l'existant |

---

## Architecture cible

```
core/indexer/
├── __init__.py
├── scanner.py              # ProjectScanner (wrap FileScanner)
├── analyzer.py             # ProjectAnalyzer (wrap AST)
├── dependency_mapper.py    # graphe de dépendances Python
└── project_summary.py      # ProjectSummary (markdown)
```

---

## Les 4 chantiers

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | ProjectScanner | `scanner.py` | 1h |
| 2 | ProjectAnalyzer | `analyzer.py` | 1h30 |
| 3 | DependencyMapper | `dependency_mapper.py` | 1h30 |
| 4 | ProjectSummary + doc | `project_summary.py`, `docs/INDEXER.md` | 1h |

Ordre validé : 1 → 2 → 3 → 4.

---

## Contraintes

- Rétrocompatibilité stricte
- Pre-commit 7/7 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique

---

## Livrables

- `core/indexer/` : scanner, analyzer, dependency_mapper, project_summary
- `tools/project/project_summary/` : tool agent
- `cli/commands/summary.py` : commande `forge summary`
- `docs/INDEXER.md` : documentation complète
- 61 tests (45 lib + 9 tool + 5 CLI + 2 intégration)

## Capacités ajoutées

- `forge summary .` → résumé markdown d'un projet
- `forge summary . --format json` → idem, machine-readable
- Tool `project_summary` utilisable par l'agent (orchestrator)
- Détection automatique : entry points, cycles, deps internes/externes, top symbols
- 0 cycle fantôme sur ForgeCode (après 3 fix de robustesse par dogfooding)

---

## Journal

Voir `journal.md`.
