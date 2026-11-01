# Bloc 9 — Prompt System

**Statut** : ✅ terminé (2026-11-01)
**Objectif** : unifier le système de prompts et templates
**Durée estimée** : 5h (3 chantiers)
**Dépendances** : blocs 1–8

---

## Contexte

ForgeCode a aujourd'hui deux mécanismes partiellement redondants :

- `utils/prompts/loader.py` (`PromptLoader`)
- `utils/templates/engine.py` (`TemplateEngine`)

Plus un validateur (`core/prompt_validator.py`) et une structure
de prompts (`prompts/` avec `autonomous/`, `global/`, `react/`).

Il manque :

- un point d'entrée unique `PromptManager`
- une injection propre des variables runtime (`context`, `tools`,
  `memory`, `goal`)
- une composition pipeline documentée

Ce bloc unifie l'existant, ne réinvente rien, et documente.

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | Pas de Jinja2 | Le custom existant suffit, éviter une dépendance |
| 2 | `PromptManager` devient le point d'entrée | Un seul import pour les agents |
| 3 | `PromptLoader` et `TemplateEngine` restent utilisables (dépréciés) | Rétrocompat stricte |
| 4 | Les prompts restent en markdown dans `prompts/` | Cohérent avec l'existant |
| 5 | Validation renforcée via `PromptValidator` | Déjà présent, à brancher |

---

## Architecture cible

```
utils/prompts/
├── __init__.py
├── loader.py           # existant (déprécié au profit de PromptManager)
└── manager.py          # NOUVEAU : PromptManager

core/prompt_validator.py  # existant, à brancher dans PromptManager
prompts/                  # existant (autonomous, global, react)
```

---

## Les 3 chantiers

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | PromptManager (unification) | `utils/prompts/manager.py` | 2h |
| 2 | Injection runtime + composition | `utils/prompts/manager.py` (suite), tests | 2h |
| 3 | Doc `docs/PROMPTS.md` + dépréciation | `docs/PROMPTS.md`, docstrings | 1h |

Ordre validé : 1 → 2 → 3.

---

## Contraintes

- Rétrocompatibilité stricte : `PromptLoader` et `TemplateEngine`
  continuent de fonctionner
- Pre-commit 7/7 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique

---

## Journal

Voir `journal.md` — bloc terminé le 2026-11-01.

**Commits** :
- `f779f5c` — feat(prompts): add unified PromptManager
- `b3a6dc7` — feat(prompts): add runtime variable injection and composition
- `e41088c` — docs(prompts): add PROMPTS.md, close bloc 9
