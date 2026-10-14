# Bloc 9 — Chantier 1 : PromptManager

**Statut** : à démarrer
**Durée estimée** : 2h
**Dépendances** : aucune (démarrage du bloc 9)

---

## Objectif

Créer `utils/prompts/manager.py` : un point d'entrée unique qui
encapsule `PromptLoader` + `TemplateEngine` + `PromptValidator`.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `PromptManager` compose, ne réimplémente pas |
| 2 | API : `load(name)`, `render(name, **vars)`, `validate_all()` |
| 3 | Cache en mémoire (réutilise celui de `PromptLoader`) |
| 4 | Fallback explicite si prompt introuvable |
| 5 | `PromptLoader` reste utilisable (déprécié en docstring) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/utils/prompts/manager.py`**

Contenu :

- `PromptManager` :
  - `__init__(base_path: str | None = None)`
  - `load(name: str, required: bool = True) -> str`
  - `render(name: str, **vars) -> str`
  - `agent(agent_name: str, key: str, **vars) -> str`
    (délègue à `TemplateEngine.agent`)
  - `validate_all() -> dict[str, Any]` (délègue à `PromptValidator`)
  - `clear_cache() -> None`
- Construit un `PromptLoader` et un `TemplateEngine` internes
  (composition)

**`tests/utils/prompts/test_manager.py`**

Tests :

- `load` retourne le contenu d'un prompt existant
- `load` lève `FileNotFoundError` si `required=True` et absent
- `load` retourne `""` si `required=False` et absent
- `render` injecte les variables `{{VAR}}`
- `agent` délègue à `TemplateEngine.agent`
- `validate_all` retourne un dict cohérent
- `clear_cache` vide le cache
- comportement identique à `PromptLoader` sur les mêmes fichiers

### Fichiers à modifier

**`src/forgecode/utils/prompts/__init__.py`**

- exporter `PromptManager`, `PromptLoader` (rétrocompat)

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/utils/prompts/loader.py`
2. `src/forgecode/utils/templates/engine.py`
3. `src/forgecode/core/prompt_validator.py`
4. `src/forgecode/utils/prompts/__init__.py`
5. `tests/agents/test_autonomous_templates.py`
6. `tests/core/test_prompt_validator.py`

---

## Commit cible

```
feat(prompts): add unified PromptManager
```

---

## Critères de validation

- [ ] `manager.py` créé
- [ ] Composition `PromptLoader` + `TemplateEngine` + `PromptValidator`
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
