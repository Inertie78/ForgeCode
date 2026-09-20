# conftest.py (à la racine du projet)

"""
Configuration pytest globale.

Empêche la collecte des fichiers de code source qui
commencent par 'test_' mais ne sont pas des tests.
"""

collect_ignore_glob = [
    "agents/**/test_*.py",
    "tools/**/test_*.py",
    "core/**/test_*.py",
    "utils/**/test_*.py",
    "models/**/test_*.py",
    "sandbox/**/test_*.py",
]

CONTROLLED_FILES = (
    "test.txt",
    "factorial.py",
    "test_factorial.py",
    "conftest.py",  # 🆕
)
