# tests/sandbox/conftest.py

"""Skip les tests no_xdist quand xdist est actif.

Ce conftest est au niveau du répertoire sandbox/, donc il s'exécute
dans chaque worker xdist avant la collecte des tests de ce répertoire.
Le skip s'applique donc aux workers, contrairement à un hook dans
tests/conftest.py qui ne s'exécute que dans le contrôleur.

On utilise `numprocesses` (l'option -n) au lieu de `dist` (la
stratégie de distribution), parce que `dist` n'est pas toujours
disponible dans les workers xdist.
"""

import pytest

# tests/conftest.py (temporaire, pour diagnostic)
import tracemalloc

def pytest_sessionstart(session):
    tracemalloc.start()

def pytest_sessionfinish(session, exitstatus):
    snapshot = tracemalloc.take_snapshot()
    for stat in snapshot.statistics("lineno")[:10]:
        print(f"{stat.traceback}: {stat.size / 1024 / 1024:.1f} MB")

def pytest_collection_modifyitems(config, items):
    if not hasattr(config, "workerinput") and not getattr(config.option, "numprocesses", None):
        return
    skip_no_xdist = pytest.mark.skip(reason="no_xdist")
    for item in items:
        if "no_xdist" in item.keywords:
            item.add_marker(skip_no_xdist)
