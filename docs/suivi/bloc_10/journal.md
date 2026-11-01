# Bloc 10 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 10.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| — | 0.5. Fix SandboxManager (protected dirs by segment) | ✅ | Bug `startswith` → `parts[0] in` |
| — | 0. Tests SandboxManager | ✅ | 20 tests, dont 5 non-régression |
| — | 1. PermissionManager | ✅ | 17 tests |
| — | 2. SecurityLogger | à démarrer | — |
| — | 3. Confirmations | à démarrer | — |
| — | 4. ProcessLimits + doc | à démarrer | — |
---

## Décisions prises en cours de route

- Fix `manager.py` : `startswith(protected)` → `parts[0] in PROTECTED_DIRS`
  (bug latent : `configuration/` matchait `config`, `.gitignore` matchait `.git`).
- Renommage `tests/unit/test_sandbox.py` → `test_write_file_sandbox.py`
  (le fichier testait `WriteFileTool`, pas `SandboxManager`).

---

## Blocages rencontrés

(vide)

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | — |
| LOC ajoutées | +5 (manager.py), +~220 (tests) |
| Tests ajoutés | +20 (manager) +17 (permissions) = **+37** |
| Commits | 4 |
