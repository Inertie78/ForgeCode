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

- `make config` — affiche la config effective
- `ENVIRONMENT=debug make test-automated` — mode verbeux
- `make test-automated` — mode normal (test)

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

    from models.core.model_loader import ModelLoader

    entry = mm.registry.get_entry("general_llama")
    entry["config"].n_gpu_layers = 20  # override explicite
    model = mm.get("general_llama")

Le benchmark utilise ce mécanisme pour forcer une config sans polluer `models.json`.


## Optimisations Ollama testées

### `OLLAMA_KV_CACHE_TYPE=q8_0` ✅

**Gain** : -466 MB VRAM (10.1 GB → 9.6 GB), +1.6% tok/s.

**Testé sur** : `qwen2.5-coder:14b-instruct-q4_K_M`, RTX 3060 12 GB.

**Décision** : gardé.

### `OLLAMA_FLASH_ATTENTION=1` ❌

**Gain** : aucun (-2% tok/s, VRAM identique).

**Testé sur** : même modèle, même GPU.

**Décision** : retiré.

### `OLLAMA_NUM_PARALLEL=2` ⏸️

**Gain** : throughput × 2 (si multi-agents).

**Risque** : +1-2 GB VRAM.

**Décision** : pas maintenant (max_parallel_agents=1).
