# examples/refactor-demo/tests/conftest.py

"""Ajoute la racine du projet au PYTHONPATH pour les tests."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
