# benchmarks/simple/__init__.py

"""
Benchmark simple ForgeCode.

Mesure les performances LLM sur des tâches atomiques :
    - plan   : génération de plan JSON
    - code   : écriture de code Python
    - review : détection de bug

Métriques :
    - latence totale
    - TTFT (streaming)
    - tokens/s
    - VRAM pic
    - RAM pic
    - score objectif (0.0 à 1.0)

API publique :
    - harness.run_benchmark(...)  → orchestration
    - scorer.score(...)           → qualité
    - report.render(...)          → rapport markdown
    - run.main()                  → CLI

Pour lancer :
    python -m benchmarks.simple.run
"""

from __future__ import annotations

__all__: list[str] = []
