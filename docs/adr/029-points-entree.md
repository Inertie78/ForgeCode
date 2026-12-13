# ADR-029 : Points d'entrée physiques vs point d'entrée utilisateur

**Statut** : Accepté (2026-12-13)

## Contexte

Question : « on a toujours le dossier `cli` et `app.py`, on avait dit
une entrée ? ». Ambiguïté entre **point d'entrée physique** et **point
d'entrée utilisateur**.

## Décision

Il y a **2 points d'entrée physiques** :
- `cli/app.py` : point d'entrée du binaire `forge` (déclaré dans
  `pyproject.toml` `[project.scripts]`).
- `chat/tui/app.py` : point d'entrée de la TUI (boucle prompt_toolkit).

Il y a **1 point d'entrée utilisateur** :
- `forge` (sans arg) → TUI
- `forge chat` → TUI
- `forge <cmd>` → CLI one-shot

## Justification

- **Contrainte technique** : `pyproject.toml` impose 1 point
  d'entrée (`cli/app.py:main`).
- **Contrainte UX** : un CLI one-shot n'a aucun sens en TUI (il
  mourrait immédiatement), une TUI n'a aucun sens en one-shot
  (elle attendrait une entrée qui ne vient jamais).
- **L'unification est logique, pas physique**.

## Conséquences

- `commands/` = cœur (logique unifiée).
- `cli/app.py` et `chat/tui/app.py` = entrées (consomment le cœur).
- **Aucune duplication** de logique métier.
- **2 dossiers** = normal, pas une dette.
