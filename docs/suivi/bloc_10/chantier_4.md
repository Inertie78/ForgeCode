# Bloc 10 — Chantier 4 : ProcessLimits + doc

**Statut** : à démarrer (après chantier 3)
**Durée estimée** : 2h30
**Dépendances** : chantiers 1, 2, 3

---

## Objectif

Factoriser les rlimits (CPU / mémoire / taille fichier) dans
`sandbox/process_limits.py`, réutilisables partout. Produire
`docs/SANDBOX.md`. Clore le bloc 10.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Rlimits factorisés depuis `benchmarks/agentic/sandbox/environ.py` |
| 2 | Fallback silencieux si indisponible (macOS, Windows) |
| 3 | `ProcessLimits` : dataclass frozen (cpu_s, mem_bytes, fsize_bytes) |
| 4 | `apply_limits()` : callable pour `preexec_fn` |
| 5 | Pas de modification des tools existants (adoption progressive) |

---

## Livrables

### Fichiers à créer

**`src/forgecode/sandbox/process_limits.py`**

Contenu :

- `ProcessLimits` : dataclass frozen avec
  - `cpu_s: int = 15`
  - `mem_bytes: int = 2 * 1024**3`
  - `fsize_bytes: int = 64 * 1024**2`
- `apply_limits(limits: ProcessLimits) -> None` :
  - applique via `resource.setrlimit`
  - fallback silencieux sur exception
- `make_preexec(limits: ProcessLimits) -> Callable[[], None]` :
  - retourne un callable utilisable en `preexec_fn`

**`tests/sandbox/test_process_limits.py`**

Tests :

- `ProcessLimits` par défaut cohérent
- `apply_limits` ne lève pas
- `make_preexec` retourne un callable
- `make_preexec` applique les bonnes valeurs (via subprocess court)
- immuabilité de `ProcessLimits`

### Fichiers à modifier

**`src/forgecode/sandbox/__init__.py`**

- exporter `ProcessLimits`, `apply_limits`, `make_preexec`

### Fichiers à créer

**`docs/SANDBOX.md`**

Sections :

1. Vue d'ensemble
2. `SandboxManager` (existant)
3. `PermissionManager` (chantier 1)
4. `SecurityLogger` (chantier 2)
5. `ConfirmationManager` (chantier 3)
6. `ProcessLimits` (chantier 4)
7. Politique de sécurité par défaut
8. Exemples d'usage
9. Limites et pistes futures

### Fichiers à modifier

**`docs/ROADMAP.md`**

- passer bloc 10 en terminé

**`docs/suivi/bloc_10/README.md`**

- passer bloc en terminé

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/sandbox/__init__.py`
2. `src/forgecode/sandbox/manager.py`
3. `src/forgecode/sandbox/permissions.py`
4. `src/forgecode/sandbox/security_logs.py`
5. `src/forgecode/sandbox/confirmations.py`
6. `src/forgecode/benchmarks/agentic/sandbox/environ.py`
7. `docs/ROADMAP.md`

---

## Commit cible

```
feat(sandbox): add ProcessLimits + SANDBOX.md, close bloc 10
```

---

## Critères de validation

- [ ] `process_limits.py` créé
- [ ] `docs/SANDBOX.md` complet
- [ ] `docs/ROADMAP.md` mis à jour
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
