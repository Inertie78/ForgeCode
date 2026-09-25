# benchmarks/agentic/sandbox.py

"""
Sandbox d'exécution du code généré (à venir).

Responsabilités :
    - exécuter le code Python généré (exec isolé)
    - lancer les tests (pytest subprocess)
    - capturer stdout/stderr
    - timeout configurable
    - retourner un SandboxResult structuré

Sécurité :
    - namespace vide (pas d'accès aux globals)
    - timeout strict
    - forbidden patterns (os, sys, subprocess, import)
"""

from __future__ import annotations

__all__: list[str] = []
