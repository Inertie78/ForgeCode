# Exemples ForgeCode

Trois projets d'exemple pour découvrir ForgeCode.

## Prérequis

- ForgeCode installé : `pip install -e .` (depuis la racine du repo)
- Le binaire `forgecode` doit être dans le `PATH` (ou active le venv)

## Les exemples

| Exemple | Description | Commande |
|---------|-------------|----------|
| [`python-cli/`](python-cli/) | CLI Python minimal avec test | `cd python-cli && forgecode init --yes && pytest` |
| [`fastapi-mini/`](fastapi-mini/) | API FastAPI minimale avec test | `cd fastapi-mini && forgecode init --yes && pytest` |
| [`refactor-demo/`](refactor-demo/) | Fichier monolithique à refactorer (pattern guards) | `cd refactor-demo && forgecode init --yes && pytest` |

## Parcours recommandé

1. **`python-cli/`** — le plus simple. Comprendre `forgecode init`, `forgecode chat`, `forgecode doctor`.
2. **`fastapi-mini/`** — un projet plus réaliste avec dépendance externe.
3. **`refactor-demo/`** — utiliser ForgeCode pour refactorer du code existant.

## Après chaque exemple

```bash
# Nettoyer le .forgecode/ créé par init
rm -rf .forgecode/
```

Chaque exemple est **autonome** : tu peux le copier ailleurs et le lancer indépendamment.
