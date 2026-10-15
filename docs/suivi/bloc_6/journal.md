# Bloc 6 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 6.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-10-15 | 1. Summarizer | ✅ terminé | Commit d1d1502 |
| — | 2. FileRanker Protocol | à démarrer | — |
| — | 2. FileRanker Protocol | à démarrer | — |
| — | 3. LexicalRanker | à démarrer | — |
| — | 4. BM25Ranker | à démarrer | — |
| — | 5. SBERTRanker | à démarrer | — |
| — | 6. HybridRanker RRF | à démarrer | — |
| — | 7. Intégration ContextManager | à démarrer | — |
| — | 8. Documentation | à démarrer | — |

---

## Décisions prises en cours de route

### D6 — Package split du summarizer
Le summarizer a été splitté en 4 modules (`models`, `ast_extractor`,
`regex_extractor`, `core`) + `__init__.py`. Raison : le module
monolithique dépassait les 500 LOC (contrainte projet), et mélangeait
4 responsabilités (data model, extraction AST, extraction regex,
orchestration). Le split est invisible pour les appelants
(ré-export depuis `__init__.py`).

### D7 — Cap AST à 500 KB
`ast.parse` sur un input pathologique (ex. 200 KB de tokens
whitespace-séparés) peut exploser en mémoire avant que Python
puisse réagir. Au-delà de 500 KB, on skip l'AST et on va
directement au regex. `MemoryError` est catché sous le cap, en
complément.

### D8 — Rendu manuel des signatures
`ast.unparse` sur un `FunctionDef` synthétique est peu fiable en
3.11 (metadata manquante). Rendu manuel via 4 helpers
(`_render_positional_args`, `_render_varargs`, `_render_kwonly_args`,
`_render_kwargs`). Verbose mais portable et testable.

---

## Blocages rencontrés

(vide)

---

## Métriques

| Temps total | ~4h (chantier 1) |
| LOC ajoutées | +1267 |
| Tests ajoutés | +38 |
| Commits | 1 (d1d1502) |
