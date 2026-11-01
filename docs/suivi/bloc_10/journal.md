# Bloc 10 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 10.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| — | 0.5. Fix SandboxManager (protected dirs by segment) | ✅ | Bug `startswith` → `parts[0] in` (commit `95d34d4`) |
| — | 0. Tests SandboxManager | ✅ | 20 tests, dont 5 non-régression (commit `95d34d4`) |
| — | Rename `test_sandbox.py` → `test_write_file_sandbox.py` | ✅ | Le fichier testait `WriteFileTool`, pas `SandboxManager` (commit `11b3765`) |
| — | 1. PermissionManager | ✅ | 17 tests, pur déclaratif sans I/O (commit `2dd08be`) |
| — | 2. SecurityLogger | ✅ | 11 tests, JSON lines + hash paths + rotation (commit `554fa24`) |
| — | 3. Confirmations | à démarrer | — |
| — | 4. ProcessLimits + doc | à démarrer | — |

---

## Décisions prises en cours de route

### Fix SandboxManager (chantier 0.5)

- `startswith(protected)` → `parts[0] in PROTECTED_DIRS` : bug latent où
  `configuration/` matchait `config`, `.gitignore` matchait `.git`, `.envrc`
  matchait `.env`. Correction par segment, cohérente avec `PermissionManager`.

### Renommage test

- `tests/unit/test_sandbox.py` → `tests/unit/test_write_file_sandbox.py` :
  le fichier testait `WriteFileTool` via un stub `_TestSandbox` local, **pas**
  `SandboxManager`. Le nom était trompeur. Aucun changement de contenu.

### Pre-commit (optimisation)

- Hook `pytest` : `stages: [commit]` → `stages: [manual]` (ou `[push]` à
  acter). Coût par commit passé de ~50–80s à ~3–5s. `pytest -q` à lancer
  manuellement en fin de bloc (ou via `pre-push`).
- Hook `pylint-10` : `bash -c 'pylint ... --fail-under=10'` avec
  `pass_filenames: false` → `bash -c 'pylint --fail-under=10 "$@"' --`
  avec `pass_filenames: true`. **Une seule invocation** par commit, peu
  importe le nombre de fichiers. Coût : ~2–5s.

### Corrections dette pylint

- **W1309** (`cli/commands/memory.py:92`) : f-string sans interpolation
  → retrait du préfixe `f`.
- **W0622** (`utils/templates/engine.py:59,83`) : paramètre `**vars` qui
  masque le builtin `vars` → renommé en `**template_vars` dans `render()`
  et `agent()`. Aucun impact appelant (capture kwargs name-agnostic).

### SecurityLogger (chantier 2)

- **JSON lines** : 1 événement = 1 ligne JSON, parseable/filtrable.
- **Hash du path** (`sha256(path)[:16]`) : jamais de path brut dans les
  logs → zéro fuite de secret (`.ssh/`, `.env`, tokens).
- **`ReasonCode` normalisé** : pas de strings libres dans `reason`.
- **`reason_detail` séparé** : responsabilité du caller de sanitiser.
- **`delay=True`** : pas de fichier créé tant qu'aucun log.
- **`propagate=False`** : logger isolé du root logger applicatif.
- **Catch-all** : ne lève jamais, fallback best-effort via stdlib logging.

---

## Blocages rencontrés

- **(résolu)** Pre-commit `pytest` trop lent (~50–80s/commit) → config
  optimisée + `stages: [manual]` (ou `[push]` à acter).
- **(résolu)** Warnings préexistants (`W1309`, `W0622`) révélés par
  `pass_filenames: true` → corrigés, pas désactivés.
- **(résolu)** Commit `SecurityLogger` bloqué par `end-of-file-fixer` sur
  `__init__.py` → re-staging après correction, commit `554fa24`.

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | — |
| LOC ajoutées (prod) | +5 (manager.py), +~250 (security_logs.py), +21 (__init__.py, constants.py) |
| LOC ajoutées (tests) | +129 (test_manager.py), +188 (test_security_logs.py), +144 (test_permissions.py) |
| Tests ajoutés | +20 (manager) +17 (permissions) +11 (security_logs) = **+48** |
| Commits | **7** (`95d34d4`, `11b3765`, `2dd08be`, `554fa24`, `394f078`, `5064ffe`, `5e726ba`) |
| Pre-commit | 8/8 sur chaque commit |
| Pylint | 10/10 sur tout le projet |
| Pytest global | 3172 passed, 1 deselected |

---

## Convention pre-commit (bloc 10+)

- Hooks actifs au commit : 6 rapides + `pylint` (fichiers modifiés seulement).
- `pytest` : stage `[manual]` (ou `[push]` à acter).
  Lancer avant `git push` : `pytest -q` ou `pre-commit run pytest --all-files`.
- Checklist fin de bloc : `pytest -q` + `pylint src/forgecode --fail-under=10` verts.
