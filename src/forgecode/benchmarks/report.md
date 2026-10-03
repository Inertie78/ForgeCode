# Benchmark ForgeCode — Ollama vs llama.cpp

**Date** : 2026-09-21 17:55:44
**Modèle** : `llama3.1:8b` (Ollama) vs `Llama-3.1-8B-Instruct-Q4_K_M.gguf` (llama.cpp)
**Cellules** : 3
**Runs mesurés par cellule** : 5
**Warmup (jeté) par cellule** : 1
**OS** : Linux 6.1.0-53-amd64
**Python** : 3.11.2

---

## Résultats par cellule

| Task | Backend | n_gpu_layers | Latency (s) | TTFT (s) | tok/s | VRAM peak (MB) | RAM peak (MB) | Score | Pass | Errors |
|---|---|---|---|---|---|---|---|---|---|---|
| code | llama_cpp | -1 | 0.340 | 0.000 | 55.99 | 11410 | 865 | 1.000 | 100% | 0 |
| plan | llama_cpp | -1 | 1.617 | 0.000 | 61.88 | 11374 | 875 | 1.000 | 100% | 0 |
| review | llama_cpp | -1 | 1.357 | 0.000 | 61.20 | 11349 | 883 | 1.000 | 100% | 0 |

## Verdict par tâche

- **code** → `llama_cpp` (n_gpu_layers=-1) : score=1.000, latency=0.340s, tok/s=55.99, pass=100%
- **plan** → `llama_cpp` (n_gpu_layers=-1) : score=1.000, latency=1.617s, tok/s=61.88, pass=100%
- **review** → `llama_cpp` (n_gpu_layers=-1) : score=1.000, latency=1.357s, tok/s=61.20, pass=100%

## Verdict global

### Ollama (`llama3.1:8b`)

- Score moyen : 0.000
- Latence moyenne : 0.000 s
- Débit moyen : 0.00 tok/s
- VRAM pic moyenne : 0 MB
- Cellules valides : 0

### llama.cpp

#### n_gpu_layers = -1

- Score moyen : 1.000
- Latence moyenne : 1.105 s
- Débit moyen : 59.69 tok/s
- VRAM pic moyenne : 11378 MB
- Cellules valides : 3
