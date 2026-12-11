# Machines — Configuration ForgeCode

**Machine principale** : PC fixe (Debian 12).
Développement, tests, benchmarks et usage quotidien sur cette machine.

---

## Machine principale (fixe)

| Composant | Valeur |
|-----------|--------|
| **OS** | Debian 12 |
| **CPU** | AMD Ryzen 5 7600X (6 cœurs / 12 threads, AVX-512, 5,3 GHz boost) |
| **RAM** | 61 Go |
| **GPU** | NVIDIA RTX 3060, **12 Go VRAM** |
| **Driver** | (à compléter) |
| **CUDA** | (à compléter) |

### Capacités

- **Modèles 14B Q4** : confortable (~9 Go VRAM)
- **Modèles 16B Q4** : OK (~10 Go VRAM)
- **Modèles 8B Q8** : OK (~9 Go VRAM)
- **Deux modèles simultanés** : OK si total < 11 Go
- **Embeddings** : `nomic-embed-text`, `all-MiniLM-L6-v2` → OK
- **ChromaDB** : OK (RAM abondante)
- **Modèle CPU-only** : 32B Q4 (~5-8 tok/s), 70B Q4 (~2-3 tok/s)

### Sweet spot

- **Coding** : deepseek-coder-v2:16b (Q4_K_M)
- **Planner / Architect** : qwen2.5-coder:14b (Q4_K_M)
- **Reasoning / Debug** : deepseek-r1:14b (Q4_K_M)
- **Reviewer** : llama3.1-8b GGUF (llama.cpp)
- **Fallback** : phi3:medium
- **Embeddings** : nomic-embed-text

---

## Configuration Ollama

### Modèles à installer

```
ollama pull qwen2.5-coder:14b          # ~9 Go   (planner, architect)
ollama pull deepseek-coder-v2:16b      # ~10 Go  (coding)
ollama pull deepseek-r1:14b            # ~9 Go   (reasoning, debugger, analysis)
ollama pull deepseek-r1:7b             # ~4,7 Go (reasoning_light)
ollama pull phi3:medium                # ~7 Go   (fallback)
ollama pull nomic-embed-text           # ~300 Mo (embeddings)
```

**Note** : le reviewer tourne en **llama.cpp** (pas Ollama) avec le GGUF :

```
/media/inertie/weights/models/gguf/Llama-3.1-8B-Instruct-Q4_K_M.gguf
```

### Politique mono-instance

Ollama gère déjà le chargement à la demande. Pour ne pas saturer la VRAM :

```
# /etc/systemd/system/ollama.service.d/override.conf
[Service]
Environment="OLLAMA_MAX_LOADED_MODELS=1"
Environment="OLLAMA_KEEP_ALIVE=5m"
Environment="OLLAMA_NUM_PARALLEL=1"
```

Puis :

```
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

### Vérification

```
# VRAM utilisée
nvidia-smi

# Modèles chargés en VRAM
ollama ps

# Modèles disponibles
ollama list

# Test rapide
ollama run qwen2.5-coder:14b "Écris une fonction fibonacci en Python"
```

---

## Configuration ForgeCode

### Fichier `config/forgecode.models.json`

Le projet utilise **9 modèles** répartis sur 2 backends :

| Rôle | Modèle | Backend | Taille | Tier |
|------|--------|---------|--------|------|
| planner | qwen2.5-coder:14b | ollama | ~9 Go | heavy |
| coding | deepseek-coder-v2:16b | ollama | ~10 Go | heavy |
| reasoning | deepseek-r1:14b | ollama | ~9 Go | heavy |
| reasoning_light | deepseek-r1:7b | ollama | ~4,7 Go | core |
| debugger | deepseek-r1:14b | ollama | ~9 Go | heavy |
| analysis | deepseek-r1:14b | ollama | ~9 Go | heavy |
| reviewer | llama3.1-8b GGUF | llama_cpp | ~5 Go | core |
| architect | qwen2.5-coder:14b | ollama | ~9 Go | heavy |
| fallback | phi3:medium | ollama | ~7 Go | ephemeral |

### Stratégie

- **Planner + Architect** : qwen2.5-coder:14b (structurel, JSON)
- **Coding** : deepseek-coder-v2:16b (spécialisé code)
- **Debugger + Analysis** : deepseek-r1:14b (reasoning)
- **Reviewer** : llama3.1-8b en llama.cpp (context 8192, tourne en prod)
- **Fallback** : phi3:medium (léger, rapide)

### Mapping agents → modèles

| Agent | Rôle utilisé | Modèle réel |
|-------|--------------|-------------|
| PlannerAgent | planner | qwen2.5-coder:14b |
| CodingAgent | coding | deepseek-coder-v2:16b |
| DebuggerAgent | debugger | deepseek-r1:14b |
| ReviewerAgent | reviewer | llama3.1-8b (llama.cpp) |
| ReviewerStrictAgent | reviewer | llama3.1-8b (llama.cpp) |
| ArchitectAgent | architect | qwen2.5-coder:14b |
| AnalysisAgent | analysis | deepseek-r1:14b |
| Fallback général | fallback | phi3:medium |

### Politique VRAM

- **Ollama** : mono-instance (`OLLAMA_MAX_LOADED_MODELS=1`)
- **llama.cpp** : charge le GGUF reviewer à la demande, libère
  la VRAM via `close()` explicite
- **Ne pas cohabiter** : 14B Ollama (~9 Go) + 8B llama.cpp avec
  `n_ctx=8192` (~6 Go) = ~15 Go → **dépasse les 12 Go de la RTX 3060**
- **Conséquence** : le `ModelManager` gère l'éviction automatique

### Context window

- Modèles Ollama : `num_ctx = 4096` par défaut
  (**8192 possible** vu la VRAM disponible, à activer par rôle)
- Reviewer llama.cpp : `n_ctx = 8192` (**config actuelle, tourne en prod**)

### Context window (bloc 6 — cible)

**Intention** (à valider lors du chantier 1) :

- `max_tokens = 8192` (au lieu de 4096 par défaut)
- `context_ratio = 0.6` → 4915 tokens effectifs
- `safety_margin = 0.15` → ~4178 tokens utiles

Ces valeurs seront **confirmées ou ajustées** pendant le bloc 6.

---

## Configuration VS Code (Continue.dev)

Voir `docs/VSCODE_SETUP.md` (à créer).

**Résumé** :

- **Chat** : qwen2.5-coder:14b ou deepseek-coder-v2:16b
- **Autocomplete** : qwen2.5-coder:1.5b (à installer)
- **Embeddings** : nomic-embed-text
- **VRAM totale** : ~10 Go → tient dans 12 Go

---

## Notes matérielles

- **AVX-512** (Ryzen 7600X) : accélère les opérations matricielles
  en CPU-only (llama.cpp)
- **61 Go RAM** : permet ChromaDB, index RAG, caches, et plusieurs
  services (Ollama + VS Code + Continue) sans souci
- **12 Go VRAM** : sweet spot pour les modèles 14B-16B Q4 full GPU

---

## Impact sur les blocs ForgeCode

Ce que la config matérielle (RTX 3060 12 Go, 61 Go RAM, Ryzen 7600X)
**permet** pour chaque bloc de la roadmap.

| Bloc | Statut | Ce que la machine permet |
|------|--------|--------------------------|
| **6 (Context)** | en cours | `num_ctx = 8192` possible pour tous les modèles (bloc 6 à confirmer) |
| **6 (SBERT)** | à faire | `all-MiniLM-L6-v2` (~80 Mo) cohabite sans problème avec les modèles Ollama |
| **6 (BM25)** | à faire | `rank-bm25` : CPU pur, zéro VRAM |
| **7 (Memory RAG)** | à faire | ChromaDB + `nomic-embed-text` : 61 Go RAM → index confortable |
| **8 (Indexer)** | à faire | Analyse AST profonde : RAM abondante, pas de compromis |
| **15 (Tests E2E)** | à faire | Modèles 14B/16B déjà config → moins d'échecs qu'avec un 8B |
| **24 (Packaging)** | à faire | Aucun impact matériel |
| **30 (Polish)** | à faire | Continue.dev : chat 14B + autocomplete 1.5B + embeddings → ~10 Go VRAM |

**Note** : les modèles 14B/16B sont **déjà** la config actuelle
(`config/forgecode.models.json`), pas un changement à venir.

---

## Historique

- **2026-10-14** : création. Machine cible = PC fixe uniquement.
  Reviewer llama.cpp avec `n_ctx=8192` (config tourne en prod).
