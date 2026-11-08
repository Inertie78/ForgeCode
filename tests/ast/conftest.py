# tests/ast/conftest.py

"""Fixtures partagées pour tests/ast/.

Chaque test de ce répertoire est dans son propre worker xdist
(pour éviter la contamination de _AST_IO_POOL entre tests).
"""

import pytest


def pytest_collection_modifyitems(config, items):
    """Assigne un groupe xdist unique à chaque test de tests/ast/."""
    numprocesses = config.getoption("numprocesses", default=None)
    if not numprocesses:
        return  # pas de xdist, pas besoin de groupes

    for item in items:
        # Groupe unique par test
        group = f"ast_{item.name}"
        item.add_marker(pytest.mark.xdist_group(group))
