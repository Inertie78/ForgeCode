# Bloc 9 — Chantier 3 : Doc + dépréciation

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 1h
**Dépendances** : chantiers 1, 2

---

## Objectif

Documenter le système de prompts dans `docs/PROMPTS.md`, marquer
`PromptLoader` comme déprécié en docstring, et clore le bloc 9.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `PromptLoader` : déprécié en docstring uniquement (pas `@deprecated`) |
| 2 | `TemplateEngine` : conservé, non déprécié (utilisé en interne) |
| 3 | `docs/PROMPTS.md` couvre l'existant et le nouveau |
| 4 | `docs/ROADMAP.md` mis à jour |

---

## Livrables

### Fichiers à créer

**`docs/PROMPTS.md`**

Sections :

1. Vue d'ensemble
2. Structure `prompts/` (autonomous, global, react)
3. `PromptManager` : rôle, API, composition
4. Variables runtime (`{{context}}`, `{{tools}}`, `{{memory}}`, `{{goal}}`)
5. Validation via `PromptValidator`
6. Migration depuis `PromptLoader` / `TemplateEngine`
7. Exemples d'usage
8. Limites et pistes futures

### Fichiers à modifier

**`src/forgecode/utils/prompts/loader.py`**

- ajouter un marquage déprécié en docstring

**`src/forgecode/utils/prompts/__init__.py`**

- exporter `PromptManager` en tête

**`docs/ROADMAP.md`**

- passer bloc 9 en terminé

**`docs/suivi/bloc_9/README.md`**

- passer bloc en terminé

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/utils/prompts/manager.py`
2. `src/forgecode/utils/prompts/loader.py`
3. `docs/ROADMAP.md`

---

## Commit cible

```
docs(prompts): add PROMPTS.md, close bloc 9
```

---

## Critères de validation

- [ ] `docs/PROMPTS.md` complet
- [ ] `PromptLoader` déprécié en docstring
- [ ] `docs/ROADMAP.md` mis à jour
- [ ] Pre-commit 7/7

---

## Journal

(vide)
