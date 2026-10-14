# Bloc 10 — Sandbox avancée

**Statut** : à démarrer
**Objectif** : durcir la sécurité des actions autonomes
**Durée estimée** : 10h (4 chantiers)
**Dépendances** : blocs 1–9

---

## Contexte

ForgeCode exécute déjà des commandes et modifie des fichiers via :

- `SandboxManager` (résolution de chemins sécurisée)
- `RunCommandTool` (FORBIDDEN_TOKENS, subprocess sans shell)
- `ShellSecurity` (whitelist/blacklist basique)
- rlimits dans la sandbox de benchmark

Il manque :

- un `PermissionManager` explicite (lecture / écriture / exécution / suppression)
- des logs de sécurité structurés (`logs/security/`)
- des confirmations utilisateur pour les actions critiques
- une isolation subprocess généralisée (rlimits partout, pas que bench)

Ce bloc consolide ces briques **sans** réécrire l'existant.

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | `PermissionManager` en additif, pas en remplacement de `SandboxManager` | Rétrocompat stricte |
| 2 | Logs sécurité dans `logs/security/` (RotatingFileHandler) | Observabilité |
| 3 | Confirmations via callback injectable (pas de couplage CLI) | Testabilité |
| 4 | rlimits : factorisation depuis `benchmarks/agentic/sandbox/environ.py` | Réutilisation |
| 5 | Pas de container / chroot (hors scope) | Simplicité |
| 6 | Fallback silencieux si rlimits indisponibles (macOS) | Portable |

---

## Architecture cible

```
sandbox/
├── __init__.py
├── manager.py            # existant
├── permissions.py        # NOUVEAU : PermissionManager
├── security_logs.py      # NOUVEAU : SecurityLogger
├── confirmations.py      # NOUVEAU : ConfirmationProvider (Protocol)
└── process_limits.py     # NOUVEAU : rlimits factorisés
```

---

## Les 4 chantiers

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | PermissionManager | `sandbox/permissions.py` | 2h30 |
| 2 | SecurityLogger | `sandbox/security_logs.py` | 2h30 |
| 3 | Confirmations | `sandbox/confirmations.py` | 2h30 |
| 4 | ProcessLimits + doc | `sandbox/process_limits.py`, `docs/SANDBOX.md` | 2h30 |

Ordre validé : 1 → 2 → 3 → 4.

---

## Contraintes

- Rétrocompatibilité stricte
- Pre-commit 7/7 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique

---

## Journal

Voir `journal.md`.
