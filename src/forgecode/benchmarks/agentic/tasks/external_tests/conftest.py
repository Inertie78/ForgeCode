# benchmarks/agentic/tasks/external_tests/conftest.py

"""Configuration pytest pour les tests externes.

Ce dossier contient des fichiers de tests qui seront copiés dans le
sandbox par le benchmark. Ils ne doivent PAS être collectés par pytest
directement (d'où l'absence de préfixe test_ sur les fichiers).

L'import `from solution import ...` ne résout pas statiquement (solution.py
est généré dynamiquement dans le sandbox). On ignore l'erreur.
"""
collect_ignore_glob = ["*.py"]
