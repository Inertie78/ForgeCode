# Bloc 10 — Chantier 1 : PermissionManager

**Statut** : à démarrer
**Durée estimée** : 2h30
**Dépendances** : aucune (démarrage du bloc 10)

---

## Objectif

Créer `sandbox/permissions.py` : un gestionnaire explicite des
permissions (lecture / écriture / exécution / suppression) qui
complète `SandboxManager` sans le remplacer.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `Permission` = enum : `READ`, `WRITE`, `EXECUTE`, `DELETE` |
| 2 | `PermissionManager` vérifie chemin + opération + politique |
| 3 | Politique par défaut : tout dans `workspace/`, rien hors |
| 4 | Configurable via `PermissionPolicy` (dataclass frozen) |
| 5 | Retour : `PermissionCheck` (dataclass frozen) avec `allowed: bool` + `reason: str` |
| 6 | Aucune I/O, purement déclaratif |

---

## Livrables

### Fichiers à créer

**`src/forgecode/sandbox/permissions.py`**

Contenu :

- `Permission` : enum (READ, WRITE, EXECUTE, DELETE)
- `PermissionPolicy` : dataclass frozen avec
  - `allowed_paths: tuple[str, ...] = ("workspace",)`
  - `denied_paths: tuple[str, ...] = ("config", ".git", ".env")`
  - `allow_execute: bool = True`
  - `allow_delete: bool = True`
- `PermissionCheck` : dataclass frozen
  - `allowed: bool`
  - `reason: str`
- `PermissionManager` :
  - `__init__(policy: PermissionPolicy | None = None)`
  - `check(path: str, permission: Permission) -> PermissionCheck`
  - `is_allowed(path: str, permission: Permission) -> bool`
  - Règles :
    - `denied_paths` : refus prioritaire
    - `allowed_paths` : whitelist
    - `EXECUTE` : refus si `allow_execute=False`
    - `DELETE` : refus si `allow_delete=False`

**`tests/sandbox/test_permissions.py`**

Tests :

- fichier dans `workspace/` : READ/WRITE OK
- fichier hors workspace : refus
- `.git/config` : refus (denied)
- `EXECUTE` avec `allow_execute=False` : refus
- `DELETE` avec `allow_delete=False` : refus
- `PermissionCheck` immuable
- politique par défaut cohérente

### Fichiers à modifier

**`src/forgecode/sandbox/__init__.py`**

- exporter `PermissionManager`, `Permission`,
  `PermissionPolicy`, `PermissionCheck`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/sandbox/__init__.py`
2. `src/forgecode/sandbox/manager.py`
3. `src/forgecode/core/constants.py`
4. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(sandbox): add PermissionManager (read/write/execute/delete)
```

---

## Critères de validation

- [ ] `permissions.py` créé
- [ ] Politiques configurables
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
