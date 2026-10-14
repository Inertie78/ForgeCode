# Bloc 10 — Chantier 2 : SecurityLogger

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 2h30
**Dépendances** : chantier 1

---

## Objectif

Créer `sandbox/security_logs.py` : un logger structuré qui trace
les décisions de sécurité (autorisé / refusé) dans
`logs/security/`.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Logger dédié, séparé du logger applicatif |
| 2 | Fichier : `logs/security/security.log` (RotatingFileHandler) |
| 3 | Format : timestamp + event + path + permission + reason |
| 4 | Événements typés : `PERMISSION_CHECK`, `COMMAND_BLOCKED`, `PATH_REJECTED` |
| 5 | Rotation : 10 Mo, 5 backups |
| 6 | Ne jamais faire échouer l'appelant (catch-all) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/sandbox/security_logs.py`**

Contenu :

- `SecurityEvent` : enum (`PERMISSION_CHECK`, `COMMAND_BLOCKED`,
  `PATH_REJECTED`)
- `SecurityLogger` :
  - `__init__(log_dir: str = "logs/security")`
  - `log(event: SecurityEvent, *, path: str = "", permission: str = "",
    allowed: bool, reason: str = "", **extra) -> None`
  - `log_permission_check(check: PermissionCheck, path: str,
    permission: Permission) -> None`
  - `log_blocked_command(command: str, reason: str) -> None`
  - `log_path_rejected(path: str, reason: str) -> None`
  - robuste : ne lève jamais

**`tests/sandbox/test_security_logs.py`**

Tests :

- `log_permission_check` écrit une ligne exploitable
- `log_blocked_command` écrit le bon format
- `log_path_rejected` écrit le bon format
- rotation configurée
- ne lève pas si répertoire non inscriptible

### Fichiers à modifier

**`src/forgecode/sandbox/__init__.py`**

- exporter `SecurityLogger`, `SecurityEvent`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/sandbox/permissions.py`
2. `src/forgecode/core/logger.py`
3. `src/forgecode/core/constants.py`

---

## Commit cible

```
feat(sandbox): add SecurityLogger with rotation
```

---

## Critères de validation

- [ ] `security_logs.py` créé
- [ ] Fichier `logs/security/security.log` créé
- [ ] Rotation vérifiée
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
