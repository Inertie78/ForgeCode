# Bloc 10 — Chantier 3 : Confirmations

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 2h30
**Dépendances** : chantiers 1, 2

---

## Objectif

Créer `sandbox/confirmations.py` : un mécanisme injectable de
confirmation utilisateur pour les actions critiques
(suppression massive, commandes sensibles).

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `ConfirmationProvider` = Protocol |
| 2 | Implémentations : `AutoConfirm` (tests), `DenyAllConfirm` (CI), `CallbackConfirm` (CLI) |
| 3 | `ConfirmationRequest` : dataclass frozen (action, details, severity) |
| 4 | `ConfirmationManager` : orchestrateur, appelle le provider |
| 5 | Aucun couplage CLI dans ce module (callback injecté) |
| 6 | Sévérité : `low`, `medium`, `high` |

---

## Livrables

### Fichiers à créer

**`src/forgecode/sandbox/confirmations.py`**

Contenu :

- `Severity` : enum (LOW, MEDIUM, HIGH)
- `ConfirmationRequest` : dataclass frozen
  - `action: str`, `details: dict`, `severity: Severity`
- `ConfirmationProvider` : Protocol
  - `async confirm(request: ConfirmationRequest) -> bool`
- `AutoConfirm` : accepte tout (tests)
- `DenyAllConfirm` : refuse tout (CI)
- `CallbackConfirm` : wrap d'un callable injecté
- `ConfirmationManager` :
  - `__init__(provider: ConfirmationProvider)`
  - `async request(action: str, details: dict,
    severity: Severity = Severity.MEDIUM) -> bool`
  - Politique : LOW → auto-accept, HIGH → toujours demander

**`tests/sandbox/test_confirmations.py`**

Tests :

- `AutoConfirm` accepte tout
- `DenyAllConfirm` refuse tout
- `CallbackConfirm` appelle bien le callback
- `ConfirmationManager` avec `LOW` : auto-accept
- `ConfirmationManager` avec `HIGH` : appelle le provider
- Provider qui lève : fallback deny

### Fichiers à modifier

**`src/forgecode/sandbox/__init__.py`**

- exporter `ConfirmationManager`, `ConfirmationProvider`,
  `ConfirmationRequest`, `Severity`, `AutoConfirm`,
  `DenyAllConfirm`, `CallbackConfirm`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/sandbox/permissions.py`
2. `src/forgecode/sandbox/security_logs.py`
3. `src/forgecode/core/logger.py`

---

## Commit cible

```
feat(sandbox): add ConfirmationManager with injectable provider
```

---

## Critères de validation

- [ ] `confirmations.py` créé
- [ ] Provider injectable, pas de couplage CLI
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
