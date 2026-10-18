# Configuration ForgeCode

## Cascade de résolution

1. Variables d'environnement `os.environ`
2. Fichier `.env.{ENVIRONMENT}` (ex: `.env.test`)
3. Fichier `.env.example` (fallback)
4. Défauts Pydantic dans `core/config.py`

## Environnements

| ENVIRONMENT | Fichier chargé | LOG_LEVEL | Usage |
|---|---|---|---|
| `dev` | `.env.dev` | INFO | dev quotidien |
| `debug` | `.env.debug` | DEBUG | diagnostic |
| `test` | `.env.test` | WARNING | tests automatisés |
| `prod` | `.env.prod` | INFO | production |

## Commandes

- `forge config` — affiche la config effective (CLI unifié v0.7.0+)
- `forge config --json` — config brute en JSON
- `make config` — idem via Makefile
- `ENVIRONMENT=debug make test-automated` — mode verbeux
- `make test-automated` — mode normal (test)
- `make test-automated-verbose` — variante verbeuse explicite

## Priorité de configuration (models.json vs settings.json)

ForgeCode applique une règle simple :

    models.json (extra) > settings.json

### Règle

1. Si une clé est définie dans `config/models.json` (dans `extra`), elle gagne.
2. Sinon, `config/settings.json` s'applique (via `ModelLoader._apply_*_overrides`).
3. Sinon, les valeurs par défaut du code s'appliquent (`LLMConfig`).

### Champs concernés

| Champ | models.json (extra) | settings.json | Défaut code |
|---|---|---|---|
| `n_threads` | ✅ | `llama_cpp.n_threads` | 8 |
| `n_batch` | ✅ | `llama_cpp.n_batch` | 512 |
| `n_gpu_layers` | ✅ | `llama_cpp.n_gpu_layers` | -1 |
| `n_ctx` | ✅ | — | 32768 |
| `api_url` | ✅ | `ollama.host` | — |

### Exemple

`config/models.json` :

    {
      "name": "general_llama",
      "backend": "llama_cpp",
      "extra": {
        "n_gpu_layers": 0
      }
    }

`config/settings.json` :

    {
      "llama_cpp": {
        "n_gpu_layers": 20
      }
    }

**Résultat** : `n_gpu_layers = 0` (models.json gagne).

### Override pour benchmark

Pour tester un modèle en GPU sans modifier `models.json` :

    from forgecode.models.core.model_loader import ModelLoader

    entry = mm.registry.get_entry("general_llama")
    entry["config"].n_gpu_layers = 20  # override explicite
    model = mm.get("general_llama")

Le benchmark utilise ce mécanisme pour forcer une config sans polluer `models.json`.

---

## Structure de `config/settings.json`

Valeurs actuelles (2026-10-18) :

```json
{
  "log_level": "INFO",

  "performance": {
    "max_parallel_agents": 1,
    "max_context_tokens": 4096,
    "default_temperature": 0.2
  },

  "hardware": {
    "cpu_threads": 12,
    "gpu_enabled": true,
    "gpu_memory_limit_gb": 11
  },

  "llama_cpp": {
    "n_threads": 12,
    "n_batch": 1024,
    "n_gpu_layers": 20
  },

  "ollama": {
    "host": "http://localhost:11434",
    "use_gpu": true,

    "timeouts": {
      "connect_s": 5.0,
      "read_s": 300.0,
      "write_s": 60.0,
      "pool_s": 5.0,
      "adapter_margin_s": 30.0
    },

    "planner_timeout_s": 420.0,
    "test_command_timeout_s": 600.0
  }
}
```

### Blocs

| Bloc | Champ | Description |
|---|---|---|
| `log_level` | — | Niveau de log global |
| `performance` | `max_parallel_agents` | Nombre max d'agents parallèles |
| | `max_context_tokens` | Fenêtre de contexte max |
| | `default_temperature` | Température par défaut |
| `hardware` | `cpu_threads` | Threads CPU utilisés par llama.cpp |
| | `gpu_enabled` | GPU activé |
| | `gpu_memory_limit_gb` | Limite VRAM |
| `llama_cpp` | `n_threads` | Threads CPU llama.cpp |
| | `n_batch` | Taille du batch llama.cpp |
| | `n_gpu_layers` | Couches sur GPU (`-1` = toutes) |
| `ollama` | `host` | URL du serveur Ollama |
| | `use_gpu` | GPU activé côté Ollama |
| | `timeouts.*` | Timeouts HTTP (connect/read/write/pool) |
| | `planner_timeout_s` | Timeout spécifique au planner (420 s) |
| | `test_command_timeout_s` | Timeout pour les commandes de test (600 s) |

---

## Structure de `config/ranking.json`

Config du Context Engine (ranking de fichiers). Voir
[docs/CONTEXT.md](CONTEXT.md) pour les détails.

Valeurs actuelles (2026-10-18) :

```json
{
    "strategy": "sbert",
    "bm25": {
        "k1": 1.5,
        "b": 0.75
    },
    "sbert": {
        "model": "all-mpnet-base-v2",
        "cache_folder": "~/models/sbert",
        "available_models": [
            "all-MiniLM-L6-v2",
            "all-mpnet-base-v2"
        ],
        "local_files_only": true
    },
    "hybrid": {
        "fusion": "rrf",
        "strategies": ["bm25", "sbert"],
        "weights": {
            "lexical": 0.5,
            "bm25": 1.0,
            "sbert": 1.0
        }
    }
}
```

### Blocs

| Bloc | Champ | Description |
|---|---|---|
| `strategy` | — | Stratégie par défaut (`lexical`, `bm25`, `sbert`, `hybrid`). **Défaut : `sbert`** (D-RANK-1). |
| `bm25` | `k1` | Paramètre Okapi k1 (défaut 1.5) |
| | `b` | Paramètre Okapi b (défaut 0.75) |
| `sbert` | `model` | Modèle SBERT. **Défaut : `all-mpnet-base-v2`** (D-RANK-4). |
| | `cache_folder` | Cache local (`~` expansé). Défaut : `~/models/sbert`. |
| | `available_models` | Liste blanche des modèles autorisés. |
| | `local_files_only` | **Défaut : `true`**. Aucun appel HuggingFace au chargement (D-SBERT-OFFLINE). |
| `hybrid` | `fusion` | Méthode de fusion (`rrf` uniquement). |
| | `strategies` | Stratégies fusionnées (défaut `["bm25", "sbert"]`). |
| | `weights` | Poids par stratégie (normalisés). |

### Variables d'environnement (offline SBERT)

Les cibles `make context-rank-*` utilisent :

    HF_HUB_OFFLINE=1
    TRANSFORMERS_OFFLINE=1
    HF_HUB_DISABLE_TELEMETRY=1
    HF_HUB_DISABLE_PROGRESS_BARS=1

**Pourquoi** : `sentence-transformers` fait des requêtes HEAD vers
HuggingFace à chaque instanciation (vérification de mise à jour). En
offline, ces requêtes sont supprimées → démarrage ~90s → ~30s.

**Le modèle doit déjà être en cache** (`make context-rank-download-all`).

---

## Variables d'environnement Ollama

ForgeCode utilise `OLLAMA_ENV` dans toutes les cibles `make bench-*`
et `make test-*` pour éviter les OOM :

    OLLAMA_ENV := \
        OLLAMA_MAX_LOADED_MODELS=1 \
        OLLAMA_NUM_PARALLEL=1 \
        OLLAMA_KEEP_ALIVE=60s

| Variable | Valeur | Raison |
|---|---|---|
| `OLLAMA_MAX_LOADED_MODELS` | `1` | Un seul modèle en VRAM → évite les OOM quand on enchaîne 5 configs |
| `OLLAMA_NUM_PARALLEL` | `1` | Une seule requête parallèle → comportement déterministe |
| `OLLAMA_KEEP_ALIVE` | `60s` | Décharge le modèle après 60s → libère la VRAM entre les tâches |

**Sans `OLLAMA_ENV`**, Ollama peut charger 2 modèles en parallèle
pendant `bench-all-configs`, ce qui provoque un OOM sur les GPU
< 24 GB.

Voir [docs/BENCHMARK_AGENTIC.md](BENCHMARK_AGENTIC.md) pour les détails.

---

## Configs multi-modèles

Depuis v0.8.4, plusieurs configs sont fournies :

- `config/models.json` — config par défaut (14b, legacy)
- `config/models_7b.json` — Qwen 2.5 Coder 7b
- `config/models_14b.json` — Qwen 2.5 Coder 14b
- `config/models_32b.json` — Qwen 2.5 Coder 32b
- `config/models_qwen3_27b.json` — Qwen 3.6 27b (planner/coding)
- `config/models_qwen3_30b.json` — Qwen 3 Coder 30b (MoE, coding)

Sélection via `--models-config PATH` (CLI benchmark) :

```bash
forge benchmark --mode orch --models-config config/models_7b.json
```

**Recommandation** : `models_7b.json` (même score que 32b, 3× moins d'énergie).

### Tableau des configs (résultats bench 2026-10-18)

| Config | Modèle principal | Taille | Résultat | Verdict |
|--------|------------------|--------|----------|---------|
| `models.json` | qwen2.5-coder:14b | 9 GB | 0.790 (10/13) | Legacy |
| `models_7b.json` | qwen2.5-coder:7b | 4.7 GB | **0.881 (13/13)** | 🥇 **Recommandé** |
| `models_14b.json` | qwen2.5-coder:14b | 9 GB | 0.790 (10/13) | 🥈 Alternative |
| `models_32b.json` | qwen2.5-coder:32b | 19 GB | 0.881 (13/13) | 🚫 Lent (47 Wh) |
| `models_qwen3_27b.json` | qwen3.6:27b | 17 GB | 0.504 (4/13) | ❌ Cassé |
| `models_qwen3_30b.json` | qwen3-coder:30b | 18 GB | 0.799 (10/13) | ⚠️ Moins bon que 7b |

**Énergie** (5 configs × 13 tâches) :

| Config | Énergie totale |
|--------|----------------|
| `7b` | **18.1 Wh** |
| `qwen3_30b` | 19.7 Wh |
| `14b` | 21.2 Wh |
| `32b` | 47.0 Wh |
| `qwen3_27b` | **84.2 Wh** (échecs + recommencements) |

**⚠️ `qwen3.6:27b`** : tool calling cassé via Ollama (parser
`qwen3.5` inadapté). Score ~0.03 sur `fibonacci`. Ne pas utiliser
pour le workflow agentique.

---

## Optimisations Ollama testées

### `OLLAMA_KV_CACHE_TYPE=q8_0` ✅

**Gain** : -466 MB VRAM (10.1 GB → 9.6 GB), +1.6% tok/s.

**Testé sur** : `qwen2.5-coder:14b-instruct-q4_K_M`, RTX 3060 12 GB.

**Décision** : gardé (dans `override.conf`).

### `OLLAMA_FLASH_ATTENTION=1` ❌

**Gain** : aucun (-2% tok/s, VRAM identique).

**Testé sur** : même modèle, même GPU.

**Décision** : retiré.

### `OLLAMA_NUM_PARALLEL=2` ⏸️

**Gain** : throughput × 2 (si multi-agents).

**Risque** : +1-2 GB VRAM.

**Décision** : pas maintenant (`max_parallel_agents=1` dans `settings.json`).

---

## Voir aussi

- [docs/CONTEXT.md](CONTEXT.md) — Context Engine (ranking, SBERT, cache)
- [docs/BENCHMARK_AGENTIC.md](BENCHMARK_AGENTIC.md) — benchmark agentique (5 configs, OLLAMA_ENV)
- [docs/CLI.md](CLI.md) — référence des commandes `forge`
- [docs/QUALITY.md](QUALITY.md) — quality gate
