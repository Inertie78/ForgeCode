# Sandbox & Sécurité — ForgeCode

Documentation utilisateur de la couche sandbox.

---

## 1. Vue d'ensemble

ForgeCode exécute du code et accède au filesystem via 6 composants
complémentaires :

| Composant | Rôle | Fichier |
|-----------|------|---------|
| `SandboxManager` | Résolution sécurisée des chemins (path traversal, absolus, protégés) | `sandbox/manager.py` |
| `PermissionManager` | Politique déclarative (read/write/execute/delete) | `sandbox/permissions.py` |
| `SecurityLogger` | Journal d'audit structuré (JSON lines, paths hachés) | `sandbox/security_logs.py` |
| `ConfirmationManager` | Confirmations utilisateur injectables (async) | `sandbox/confirmations.py` |
| `ProcessLimits` | Rlimits subprocess (CPU, mémoire, taille fichier) | `sandbox/process_limits.py` |
| `SandboxGateway` | Orchestrateur `resolve → check → log` (point d'entrée recommandé) | `sandbox/gateway.py` |

---

## 2. `SandboxManager` — résolution de chemins

`SandboxManager` résout les chemins relatifs au workspace et applique
les protections suivantes :

- Interdit toute sortie de la sandbox (path traversal `..`)
- Interdit les chemins absolus hors sandbox
- Interdit le double préfixe du nom du sandbox
  (ex. `workspace/foo` quand le sandbox est déjà `workspace/`)
- Interdit l'accès aux dossiers protégés (`.git`, `.env`, `config`)

### Usage

```python
from forgecode.sandbox import SandboxManager

sandbox = SandboxManager("workspace/")
path = sandbox.resolve("src/foo.py")   # -> Path absolu
path = sandbox.resolve(".git/config")  # -> SandboxError
```

### Règles de résolution

| Chemin entrant | Résultat |
|----------------|----------|
| `src/foo.py` (relatif) | ✅ Résolu sous `workspace/` |
| `/abs/path/inside` | ✅ Accepté si dans le sandbox |
| `/abs/path/outside` | ❌ `SandboxError` |
| `../etc/passwd` | ❌ `SandboxError` (traversal) |
| `workspace/foo.py` | ❌ `SandboxError` (double-prefix) |
| `.git/config` | ❌ `SandboxError` (protégé) |
| `configuration/foo.py` | ✅ Accepté (pas `.git`, pas `.env`, pas `config`) |

---

## 3. `PermissionManager` — politique déclarative

`PermissionManager` vérifie si une opération (`READ`, `WRITE`,
`EXECUTE`, `DELETE`) est autorisée sur un chemin donné, selon une
politique configurable.

**Purement déclaratif** : aucune I/O, aucun logging. La décision est
pure.

### Politique par défaut

| Champ | Valeur par défaut |
|-------|-------------------|
| `allowed_paths` | `("workspace",)` |
| `denied_paths` | `("config", ".git", ".env")` |
| `allow_execute` | `True` |
| `allow_delete` | `True` |

### Ordre d'évaluation

1. `denied_paths` → refus prioritaire
2. `allowed_paths` → whitelist
3. `EXECUTE` avec `allow_execute=False` → refus
4. `DELETE` avec `allow_delete=False` → refus
5. Sinon → autorisé

### Usage

```python
from forgecode.sandbox import (
    Permission, PermissionManager, PermissionPolicy,
)

# Défaut
mgr = PermissionManager()
check = mgr.check("workspace/foo.py", Permission.READ)
assert check.allowed

# Personnalisé
policy = PermissionPolicy(
    allowed_paths=("workspace", "tests"),
    denied_paths=("config", ".git", ".env", "secrets"),
    allow_execute=False,
)
mgr = PermissionManager(policy)
```

---

## 4. `SecurityLogger` — audit trail

`SecurityLogger` écrit un journal d'audit structuré en **JSON lines**
(1 événement = 1 ligne).

### Caractéristiques

- **Paths jamais bruts** : `sha256(path)[:16]` (zéro fuite de secret)
- **Raisons normalisées** : `ReasonCode.ALLOWED`, `DENIED_PATH`, etc.
- **`reason_detail` optionnel** : responsabilité du caller de sanitiser
- **Rotation** : 10 Mo × 5 backups, `delay=True`
- **Ne lève jamais** : fallback best-effort via `logging` stdlib
- **`propagate=False`** : logger isolé du root logger
- **Emplacement** : `logs/security/security.log`

### Événements

| Événement | Déclencheur |
|-----------|-------------|
| `permission_check` | Décision `PermissionManager` |
| `command_blocked` | Commande bloquée par `ShellSecurity` |
| `path_rejected` | Chemin rejeté par `SandboxManager` |
| `confirmation_requested` | Demande de confirmation émise |
| `confirmation_granted` | Confirmation acceptée |
| `confirmation_denied` | Confirmation refusée |
| `sandbox_gateway_allowed` | `SandboxGateway` a autorisé |
| `sandbox_gateway_denied` | `SandboxGateway` a refusé |

### Format d'une ligne

```json
{
  "ts": "2026-11-01T15:00:00+00:00",
  "event": "permission_check",
  "allowed": true,
  "reason": "ALLOWED",
  "path_hash": "a1b2c3d4e5f6a7b8",
  "permission": "read"
}
```

### Usage

```python
from forgecode.sandbox import SecurityLogger

logger = SecurityLogger(log_dir="logs/security")
logger.log_permission_check(check, "workspace/foo.py", Permission.READ)
logger.log_blocked_command("rm -rf /", "forbidden token")
logger.log_path_rejected("../etc/passwd", "PATH_TRAVERSAL")
```

---

## 5. `ConfirmationManager` — confirmations utilisateur

Mécanisme injectable de confirmation pour les actions critiques.

### Sévérités

| Sévérité | Comportement |
|----------|--------------|
| `LOW` | Auto-accepté (mais loggé) |
| `MEDIUM` | Délégué au provider |
| `HIGH` | Délégué au provider (pas d'auto-accept) |

### Providers intégrés

| Provider | Comportement |
|----------|--------------|
| `AutoConfirm` | Accepte tout (tests, automatisation) |
| `DenyAllConfirm` | Refuse tout (CI, dry-run) |
| `CallbackConfirm` | Wrap un callable (sync ou async) |

### Fail-safe

- Exception du provider → **deny**
- Timeout (défaut 30s) → **deny**
- Le manager ne lève jamais

### Usage

```python
from forgecode.sandbox import (
    ConfirmationManager, CallbackConfirm, Severity,
)

async def ask_user(request) -> bool:
    # ... demande à l'utilisateur
    return True

provider = CallbackConfirm(ask_user)
mgr = ConfirmationManager(provider, logger=security_logger)

allowed = await mgr.request(
    action="delete-many",
    details={"count": 42},
    severity=Severity.HIGH,
)
```

---

## 6. `ProcessLimits` — rlimits subprocess

Limites de ressources appliquées aux sous-processus via
`resource.setrlimit` (Unix uniquement).

### Valeurs par défaut

| Limite | Valeur | Constante |
|--------|--------|-----------|
| CPU | 15s | `RLIMIT_CPU` |
| Mémoire | 2 GiB | `RLIMIT_AS` |
| Taille fichier | 64 MiB | `RLIMIT_FSIZE` |

### Usage

```python
import subprocess
from forgecode.sandbox import ProcessLimits, make_preexec

subprocess.run(
    ["python", "script.py"],
    preexec_fn=make_preexec(ProcessLimits(cpu_s=5)),
)
```

### Fallback

Sur macOS et Windows, `resource` peut être indisponible ou
`setrlimit` restreint. Le fallback est **silencieux** : un outil qui
échoue parce qu'il n'a pas pu poser une limite est pire qu'un outil
qui tourne légèrement au-dessus de la limite.

---

## 7. Politique de sécurité par défaut

| Paramètre | Valeur par défaut |
|-----------|-------------------|
| `allowed_paths` | `("workspace",)` |
| `denied_paths` | `("config", ".git", ".env")` |
| `allow_execute` | `True` |
| `allow_delete` | `True` |
| Confirmation `LOW` | Auto-acceptée (loggée) |
| Confirmation `MEDIUM` | Provider |
| Confirmation `HIGH` | Provider |
| Timeout confirmation | 30s |
| Rlimits CPU | 15s |
| Rlimits mémoire | 2 GiB |
| Rlimits fichier | 64 MiB |
| Rotation logs | 10 Mo × 5 |

### Modifier la politique

```python
from forgecode.sandbox import PermissionPolicy, PermissionManager

policy = PermissionPolicy(
    allowed_paths=("workspace", "tests"),
    denied_paths=("config", ".git", ".env", "secrets"),
    allow_execute=False,
)
manager = PermissionManager(policy)
```

---

## 8. Exemples d'usage

### Vérifier un chemin (recommandé : `SandboxGateway`)

```python
from forgecode.sandbox import (
    SandboxGateway,
    SandboxManager,
    PermissionManager,
    Permission,
    SecurityLogger,
)

gateway = SandboxGateway(
    sandbox=SandboxManager("workspace/"),
    permissions=PermissionManager(),
    logger=SecurityLogger(log_dir="logs/security"),
)

path = gateway.resolve("src/foo.py", Permission.READ)
# -> Path absolu, autorisé, loggé
```

### Journaliser une décision isolée

```python
from forgecode.sandbox import SecurityLogger

logger = SecurityLogger(log_dir="logs/security")
logger.log_permission_check(check, "workspace/foo.py", Permission.READ)
```

### Rlimits sur subprocess

```python
import subprocess
from forgecode.sandbox import ProcessLimits, make_preexec

subprocess.run(
    ["python", "script.py"],
    preexec_fn=make_preexec(ProcessLimits(cpu_s=5, mem_bytes=1 * 1024**3)),
)
```

### Confirmation utilisateur

```python
from forgecode.sandbox import (
    ConfirmationManager, CallbackConfirm, Severity,
)

async def ask(request):
    print(f"Confirmer {request.action} ? {request.details}")
    return input("y/N: ").strip().lower() == "y"

provider = CallbackConfirm(ask)
mgr = ConfirmationManager(provider)

if await mgr.request("delete", details={"n": 5}, severity=Severity.HIGH):
    # exécuter
    ...
```

---

## 9. Limites et pistes futures

- **Pas de container** (chroot, Docker) : hors scope, mais possible
  via `ProcessLimits` + variables d'env contrôlées.
- **Pas de seccomp/pledge** : à considérer si besoin de durcissement
  supplémentaire.
- **Pas de quotas disque globaux** : `fsize_bytes` limite la taille
  d'un fichier, pas le total.
- **`SandboxGateway` non encore adopté** par les tools existants :
  adoption progressive (bloc 15 — Tests & Quality).
- **`PermissionPolicy` hardcodée** : à charger depuis la config
  (`Pydantic Settings`) dans un futur bloc.
- **Pas de signature des logs** : un attaquant avec accès au
  filesystem peut modifier `security.log`. Un append-only signé
  serait plus robuste.
- **Pas de limite sur le nombre de confirmations** : un agent peut
  spammer le provider. À considérer (rate limiting).

---

## Références

- `src/forgecode/sandbox/manager.py`
- `src/forgecode/sandbox/permissions.py`
- `src/forgecode/sandbox/security_logs.py`
- `src/forgecode/sandbox/confirmations.py`
- `src/forgecode/sandbox/process_limits.py`
- `src/forgecode/sandbox/gateway.py`
- `docs/ROADMAP.md` (bloc 10)
- `docs/suivi/bloc_10/` (journal de chantier)
