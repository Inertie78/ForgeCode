# examples/python-cli/tests/conftest.py

"""Ajoute src/ au PYTHONPATH pour les tests."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
