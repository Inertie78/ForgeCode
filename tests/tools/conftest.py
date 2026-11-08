# tests/tools/conftest.py

"""Isolation des tests tools par fichier.

Chaque fichier de tests/tools/ est exécuté dans son propre worker
xdist. Sans ça, un test qui timeout (ou laisse un thread bloqué)
contamine les tests suivants du même worker.
"""

import pytest


def pytest_collection_modifyitems(config, items):
    """Assigne un groupe xdist unique par fichier."""
    numprocesses = config.getoption("numprocesses", default=None)
    if not numprocesses:
        return  # pas de xdist, pas besoin de groupes

    for item in items:
        # Nom du fichier (sans répertoire)
        fname = item.fspath.basename
        if fname.endswith(".py"):
            fname = fname[:-3]
        group = f"tools_{fname}"
        item.add_marker(pytest.mark.xdist_group(group))
