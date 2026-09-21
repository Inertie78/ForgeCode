# benchmarks/__init__.py

"""
Harnais de benchmark ForgeCode.

Compare les backends LLM (Ollama, llama.cpp) sur des tâches
représentatives du pipeline agentique, avec des métriques
objectives :

    - latence totale
    - TTFT (time to first token)
    - tokens/s
    - VRAM pic (delta)
    - RAM pic (delta)
    - qualité (scorer objectif)

API publique :
    - harness.run_benchmark(...)  → orchestration
    - scorer.score(...)           → qualité
    - report.render(...)          → rapport markdown
    - run.main()                  → CLI

Pour lancer :
    python -m benchmarks.run
"""

from __future__ import annotations

__all__: list[str] = []
