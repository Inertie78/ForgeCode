# Bloc 9 — Chantier 2 : Injection runtime + composition

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 2h
**Dépendances** : chantier 1

---

## Objectif

Ajouter à `PromptManager` l'injection runtime des variables
standard (`context`, `tools`, `memory`, `goal`) et documenter la
composition pipeline.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Variables runtime standardisées : `{{context}}`, `{{tools}}`, `{{memory}}`, `{{goal}}` |
| 2 | Méthode dédiée : `compose(name, ctx)` qui extrait ces variables du contexte |
| 3 | Pas de format imposé : chaque prompt choisit ses variables |
| 4 | Composition = concaténation, pas de logique conditionnelle |
| 5 | Le rendu reste déterministe et testable |

---

## Livrables

### Fichiers à modifier

**`src/forgecode/utils/prompts/manager.py`**

Ajouter :

- `compose(name: str, ctx: AgentContext) -> str` :
  - extrait `context` (fichiers), `tools` (liste), `memory`
    (résumé), `goal` (user_input)
  - appelle `render(name, context=..., tools=..., memory=..., goal=...)`
- Méthodes utilitaires privées pour extraire proprement ces
  variables depuis `ctx`

### Fichiers à créer

**`tests/utils/prompts/test_composition.py`**

Tests :

- `compose` avec `ctx` minimal : variables vides injectées
- `compose` avec `ctx` riche : variables correctement formatées
- prompt sans variable : pas de crash
- composition déterministe (même `ctx` → même sortie)

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/utils/prompts/manager.py`
2. `src/forgecode/agents/core/base_agent.py` (pour `AgentContext`)
3. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(prompts): add runtime variable injection and composition
```

---

## Critères de validation

- [ ] `compose` implémenté
- [ ] Variables standard injectables
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
