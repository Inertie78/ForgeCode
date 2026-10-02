# Prompt — Bloc 17 : Performance & Scaling

Tu es un ingénieur performance spécialisé dans les systèmes IA distribués et runtime Python.

Ta mission est d’optimiser ForgeCode pour performance et scalabilité.

---

# Objectif

Rendre ForgeCode capable de :

- gérer gros projets
- gérer longues sessions agent
- exécuter tools rapidement
- réduire latence LLM
- optimiser mémoire

---

# Optimisations attendues

## Async Engine

- asyncio full architecture
- task scheduling
- concurrency safe tools

---

## Caching System

Créer cache intelligent :

- cache embeddings
- cache fichiers
- cache context
- cache LLM responses

---

## Lazy Loading

- charger modules à la demande
- réduire startup time

---

## Memory Optimization

- compression context
- pruning mémoire
- garbage cleanup agentique

---

## Batch Processing

- batch embeddings
- batch tool execution
- batch LLM calls

---

## Parallel Execution

Créer système :

- workers pool
- task queue parallèle
- async pipelines

---

## Profiling

Ajouter :

- time profiling
- memory profiling
- tool latency tracking

---

# Architecture

```text
core/performance/
├── cache_manager.py
├── task_scheduler.py
├── worker_pool.py
├── profiler.py
└── optimizer.py
```

---

# Contraintes

Utiliser :

- asyncio
- multiprocessing
- functools
- lru_cache
- psutil

---

# Livrables

1. architecture complète
2. cache system
3. task scheduler
4. worker pool
5. profiling tools
6. optimisations runtime
7. benchmarks
8. examples

---

# Objectif final

ForgeCode doit être rapide, scalable et fluide même sur gros projets.
