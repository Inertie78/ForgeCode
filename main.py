"""
Shim de compatibilité.

Permet à ``python main.py <commande>`` de continuer à fonctionner.
Le vrai point d'entrée est ``forge`` (défini dans pyproject.toml).

Usage :
    python main.py chat        # équivalent à `forge chat`
    python main.py --help      # équivalent à `forge --help`
"""

from forgecode.cli.app import main

if __name__ == "__main__":
    raise SystemExit(main())
