# tests/sandbox/conftest.py

"""Skip les tests no_xdist quand xdist est actif.

Ce conftest est au niveau du répertoire sandbox/, donc il s'exécute
dans chaque worker xdist avant la collecte des tests de ce répertoire.
Le skip s'applique donc aux workers, contrairement à un hook dans
tests/conftest.py qui ne s'exécute que dans le contrôleur.

On utilise `numprocesses` (l'option -n) et `workerinput` (présent
dans les workers xdist) au lieu de `dist` (la stratégie de
distribution), parce que `dist` n'est pas toujours disponible dans
les workers xdist.
"""

import pytest


def pytest_collection_modifyitems(config, items):
    """Skip les tests `no_xdist` quand xdist est actif."""
    # xdist est actif si on est dans un worker (workerinput existe)
    # ou si -n est passé au contrôleur (numprocesses != None/0).
    if not hasattr(config, "workerinput") and not getattr(
        config.option, "numprocesses", None,
    ):
        return  # pas de xdist, on exécute tout

    skip_no_xdist = pytest.mark.skip(
        reason="test no_xdist : incompatible avec xdist (rlimit/fork/signaux)"
    )
    for item in items:
        if "no_xdist" in item.keywords:
            item.add_marker(skip_no_xdist)
