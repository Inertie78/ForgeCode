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
| — | 3. Confirmations | ✅ | 11 tests, async + fail-safe + logging (commit `5ad75b1`) |
| — | 4. ProcessLimits + SandboxGateway + SANDBOX.md | ✅ | 15 tests, pool dédié, doc 9 sections (commit `35eb6a4`) |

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
- **Fix isolation** : `id(self)` → compteur monotone `_logger_counter`
  (évite la collision de logger après GC).

### Confirmations (chantier 3)

- **Async partout** : `ConfirmationProvider.confirm()` et
  `ConfirmationManager.request()` en `async`.
- **Fail-safe** : timeout (défaut 30s) → deny, provider exception → deny.
- **LOW auto-accepté** (loggé), MEDIUM/HIGH délégués au provider.
- **SecurityLogger intégré** : chaque demande/décision tracée avec
  `request_id` (uuid4) pour corrélation.
- **CallbackConfirm** : sync (via `asyncio.to_thread`) + async supportés.
  Fix : `iscoroutinefunction` au lieu de `isawaitable` (évite le double
  appel).

### ProcessLimits + SandboxGateway (chantier 4)

- **`ProcessLimits`** (frozen) : `cpu_s=15`, `mem_bytes=2GiB`,
  `fsize_bytes=64MiB`, factorisé depuis `benchmarks/agentic/sandbox/environ.py`.
- **`apply_limits`** : best-effort, fallback silencieux (macOS/Windows).
- **`make_preexec`** : retourne un callable pour `preexec_fn`.
- **Fix test** : `test_preexec_is_inert_when_called_directly` utilise des
  limites inertes (`cpu_s=10_000`, `mem_bytes=64GiB`) pour ne pas SIGKILL
  pytest.
- **`SandboxGateway`** : orchestre `resolve → check → log`, catch
  `SandboxError` de `SandboxManager` et log la décision.
- **`SecurityEvent`** étendu : `SANDBOX_GATEWAY_ALLOWED`,
  `SANDBOX_GATEWAY_DENIED`.

### Hang cumulatif pytest (workaround)

- **Symptôme** : `pytest -q` hang après ~75% de la suite (sans `--forked`).
- **Isolement** : tous les tests passent isolément. Toutes les
  combinaisons de 2 répertoires passent. Le hang est **cumulatif**.
- **Cause probable** : un test laisse un thread bloqué (aiofiles ou asyncio)
  qui sature le pool `asyncio` par défaut. Cumulativement, `test_core.py`
  (tests/tools/ast/tool) hang en attendant un worker libre.
- **Fix `reader.py`** (chantier 4) : pool dédié `_AST_IO_POOL` + timeout
  `_DEFAULT_READ_TIMEOUT_S=10s`. **N'a pas résolu** le hang (cause plus
  profonde).
- **Contournement adopté** : `--forked` dans `pyproject.toml` (chaque
  test dans un fork → pas d'état partagé).
- **Fix définitif** : à investiguer au **bloc 15 (Tests & Quality)**.
  Retirer `--forked` une fois le fix appliqué.
- **Coût** : `pytest -q` passe de ~25s à ~71s. Acceptable pour la stabilité.

---

## Blocages rencontrés

- **(résolu)** Pre-commit `pytest` trop lent (~50–80s/commit) → config
  optimisée + `stages: [manual]` (ou `[push]` à acter).
- **(résolu)** Warnings préexistants (`W1309`, `W0622`) révélés par
  `pass_filenames: true` → corrigés, pas désactivés.
- **(résolu)** Commit `SecurityLogger` bloqué par `end-of-file-fixer` sur
  `__init__.py` → re-staging après correction, commit `554fa24`.
- **(résolu)** Commit `Confirmations` bloqué par `end-of-file-fixer` sur
  `__init__.py` → re-staging après correction, commit `5ad75b1`.
- **(workaround)** Hang cumulatif pytest → `--forked` adopté (bloc 15
  pour la cause racine).

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | — |
| LOC ajoutées (prod) | +5 (manager.py), +~250 (security_logs.py), +~200 (confirmations.py), +~120 (gateway.py), +~80 (process_limits.py), +21 (__init__.py, constants.py) |
| LOC ajoutées (tests) | +129 (test_manager.py), +188 (test_security_logs.py), +144 (test_permissions.py), +188 (test_confirmations.py), +145 (test_gateway.py), +50 (test_process_limits.py) |
| Tests ajoutés | +20 (manager) +17 (permissions) +11 (security_logs) +11 (confirmations) +15 (gateway+process_limits) = **+74** |
| Commits | **10** (`95d34d4`, `11b3765`, `2dd08be`, `554fa24`, `394f078`, `5064ffe`, `5e726ba`, `aa39864`, `5ad75b1`, `35eb6a4`) |
| Pre-commit | 8/8 sur chaque commit |
| Pylint | 10/10 sur tout le projet |
| Pytest global | 3209 passed, 1 deselected (avec `--forked`) |
| Pytest sandbox | 74 passed (0.11s) |

---

## Convention pre-commit (bloc 10+)

- Hooks actifs au commit : 6 rapides + `pylint` (fichiers modifiés seulement).
- `pytest` : stage `[manual]` (ou `[push]` à acter).
  Lancer avant `git push` : `pytest -q` ou `pre-commit run pytest --all-files`.
- Checklist fin de bloc : `pytest -q` + `pylint src/forgecode --fail-under=10` verts.

---

## Fichiers livrés (bloc 10)

| Fichier | Rôle |
|---------|------|
| `src/forgecode/sandbox/manager.py` | Fix protected dirs (segment) |
| `src/forgecode/sandbox/permissions.py` | PermissionManager (déclaratif) |
| `src/forgecode/sandbox/security_logs.py` | SecurityLogger (JSON lines) |
| `src/forgecode/sandbox/confirmations.py` | ConfirmationManager (async) |
| `src/forgecode/sandbox/process_limits.py` | ProcessLimits (rlimits) |
| `src/forgecode/sandbox/gateway.py` | SandboxGateway (orchestrateur) |
| `src/forgecode/sandbox/__init__.py` | Exports publics |
| `src/forgecode/core/constants.py` | `SECURITY_LOGS_DIR` |
| `docs/SANDBOX.md` | Documentation utilisateur (9 sections) |
| `tests/sandbox/test_manager.py` | 20 tests |
| `tests/sandbox/test_permissions.py` | 17 tests |
| `tests/sandbox/test_security_logs.py` | 11 tests |
| `tests/sandbox/test_confirmations.py` | 11 tests |
| `tests/sandbox/test_gateway.py` | 10 tests |
| `tests/sandbox/test_process_limits.py` | 5 tests |
| `pyproject.toml` | `addopts = "-m 'not integration' --forked"` |
