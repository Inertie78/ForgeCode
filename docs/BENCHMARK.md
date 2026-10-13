# Benchmark ForgeCode — Ollama vs llama.cpp

> ⚠️ **Document historique.** Ce benchmark date de la **v0.4.x**
> (2026-09-21), avant la refonte `src/` (v0.7.0) et les Phases B/C.
> Il documente la **décision initiale** : pourquoi ForgeCode utilise
> Ollama ET llama.cpp. Les commandes `python -m benchmarks.run` n'existent
> plus (remplacées par `forge benchmark`). Conservé pour référence
> historique.

**Date** : 2026-09-21
**Version** : v0.4.5
**Machine** : Debian 12, AMD Ryzen 5 7600X, RTX 3060 12 GB, 61 GB RAM
**Modèle** : `llama3.1:8b` (Ollama) vs `Llama-3.1-8B-Instruct-Q4_K_M.gguf` (llama.cpp)
**Quantization** : Q4_K_M des deux côtés

---

## Méthodologie

### Tâches

| ID | Description | Critères |
|---|---|---|
| `plan` | Générer un plan JSON pour ajouter `greet()` à `hello.py` | JSON valide + `goal` + `steps` |
| `code` | Écrire la fonction `greet(name: str) -> str` | `ast.parse()` + signature + comportement |
| `review` | Détecter un bug dans un snippet Python | JSON valide + `bug_found=true` + mots-clés |

### Paramètres

| Paramètre | Valeur |
|---|---|
| Runs mesurés | 5 par cellule |
| Warmup | 1 par cellule (jeté) |
| Temperature | 0.0 (déterministe) |
| Max tokens | 256-512 selon la tâche |
| Seuil de score | 0.7 |
| Configuration llama.cpp | `n_gpu_layers=-1`, `n_ctx=4096`, `n_batch=512` |

### Métriques

| Métrique | Source |
|---|---|
| `latency_s` | Chrono global autour de l'appel |
| `ttft_s` | Premier token (streaming seulement) |
| `tokens_per_s` | `completion_tokens / latency_s` |
| `vram_peak_mb` | `nvidia-smi` (pic absolu) |
| `ram_peak_mb` | `psutil` (pic process Python) |
| `score` | Scorer objectif (0.0 à 1.0) |

---

## Résultats

### Ollama (`llama3.1:8b`)

| Task | Latence (s) | tok/s | Score | Pass |
|---|---|---|---|---|
| `code` | 0.517 | 38.74 | 1.000 | 100% |
| `plan` | 2.546 | 55.40 | 1.000 | 100% |
| `review` | 0.920 | 46.79 | 1.000 | 100% |
| **Moyenne** | **1.328** | **46.98** | **1.000** | **100%** |

### llama.cpp (`n_gpu_layers=-1`)

| Task | Latence (s) | tok/s | Score | Pass |
|---|---|---|---|---|
| `code` | **0.340** | **55.99** | 1.000 | 100% |
| `plan` | **1.617** | **61.88** | 1.000 | 100% |
| `review` | **1.357** | **61.20** | 1.000 | 100% |
| **Moyenne** | **1.105** | **59.69** | **1.000** | **100%** |

### Comparaison directe

| Métrique | Ollama | llama.cpp | Delta |
|---|---|---|---|
| Score | 1.000 | 1.000 | Égalité |
| Pass rate | 100% | 100% | Égalité |
| Latence moyenne | 1.328 s | **1.105 s** | **-17%** (llama.cpp) |
| tok/s moyen | 46.98 | **59.69** | **+27%** (llama.cpp) |

---

## Verdict

**llama.cpp gagne sur les 3 tâches** :
- `code` : +45% tok/s
- `plan` : +12% tok/s
- `review` : +31% tok/s

**Score identique (1.000)** : les deux backends produisent du JSON valide.

### Pourquoi llama.cpp est plus rapide

1. **Pas d'overhead HTTP** : Ollama passe par un serveur HTTP, llama.cpp est in-process.
2. **Contrôle direct** : `n_gpu_layers=-1` → 33/33 couches sur GPU.
3. **Template natif** : `create_chat_completion()` applique le template du GGUF automatiquement.
4. **Pas de gestion multi-modèles** : llama.cpp ne gère qu'un modèle à la fois.

### Pourquoi Ollama reste pertinent

1. **Gestion automatique de la VRAM** : décharge les modèles après 5 min.
2. **Multi-modèles** : switch transparent entre Qwen, DeepSeek, Llama.
3. **Model registry** : `ollama pull`, `ollama list`.
4. **Keep-alive** : modèle chaud, pas de rechargement.

---

## Recommandations

### Backend par rôle

| Rôle | Backend | Raison |
|---|---|---|
| `general` | **llama.cpp** | Modèle unique, process long, plus rapide |
| `planner` | **Ollama** | Modèle Qwen dédié, gestion auto |
| `coding` | **Ollama** | Qwen Coder, multi-modèles |
| `reasoning` | **Ollama** | DeepSeek R1, modèle spécifique |
| `reviewer` | **Ollama** | Llama3.1, chargement rapide |
| `architect` | **Ollama** | Qwen 14B, gestion VRAM |

### Configuration actuelle validée

`config/models.json` :
- `general_llama` → **llama_cpp** (`n_gpu_layers=-1`)
- Autres rôles → **ollama**

**C'est le bon équilibre.**

---

## Historique des corrections

### v0.4.5 — Fix llama.cpp (2026-09-21)

**Symptôme** : llama.cpp produisait du JSON invalide (score 0.000).

**Cause** : `LlamaPromptBuilder` générait un prompt ChatML (`<|im_start|>`), format utilisé par Qwen, pas par llama3.1.

**Correction** :
- Utilisation de `create_chat_completion()` (template natif du GGUF).
- Suppression de `prompt_builder.py`.
- Correction de `update_stats()` (lecture de `res["usage"]`).
- Correction de `complete()` (`cfg` non défini).

**Résultat** :
- Score : 0.000 → 1.000
- tok/s : 16.23 → 59.69
- Latence : 69.86 s → 1.105 s

### v0.4.4 — Fix tokens Ollama (2026-09-21)

**Symptôme** : `tok/s = 0.00` sur Ollama.

**Cause** : `ollama.Client.chat()` retourne un `ChatResponse` (objet pydantic), pas un dict.

**Correction** : `_extract_tokens()` gère les deux cas (objet + dict).

**Résultat** : tok/s : 0.00 → 46.98

---

## Reproduire le benchmark

### Depuis v0.7.0+ (CLI unifié)

```bash
cd ~/Documents/programmation/ForgeCode

# Benchmark simple (si supporté par forge benchmark, voir docs/BENCHMARK.md)
forge benchmark --mode llm --runs 5 --warmup 1

# Ou via Makefile
make bench-quick-tasks
```

**Note** : les commandes historiques `python -m benchmarks.run --backends ...`
n'existent plus depuis la refonte `src/` (v0.7.0). Voir `docs/BENCHMARK.md`
pour l'état actuel du benchmark simple.

---

## Voir aussi

- `docs/BENCHMARK.md` — benchmark simple (état actuel)
- `docs/BENCHMARK_AGENTIC.md` — benchmark agentique
- `docs/BENCH.md` — guide bench multi-modèles
