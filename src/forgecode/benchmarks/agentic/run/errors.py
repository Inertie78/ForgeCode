# benchmarks/agentic/run/errors.py

"""Exception utilisateur du CLI."""

from __future__ import annotations


class CLIError(Exception):
    """
    Erreur utilisateur du CLI (spec/tâche inconnue, arg invalide).

    Levée par les helpers, rattrapée par main() qui la transforme
    en code de sortie 1 + message sur stderr.
    """
