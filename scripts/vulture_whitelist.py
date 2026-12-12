"""Whitelist des noms que Vulture ne doit pas signaler.

Ces noms sont des paramètres de protocole (context managers,
Completer) qui sont obligatoires par la signature mais inutilisés
dans l'implémentation.

Voir :
- PEP 343 (context manager protocol) : __exit__(exc_type, exc_value, tb)
- prompt_toolkit.completion.Completer : get_completions(document, complete_event)
"""
# pylint: disable=invalid-name
# Ces noms DOIVENT être en minuscules : ils correspondent aux
# paramètres réels des protocoles (__exit__, Completer).
from __future__ import annotations

from typing import Any

# Protocole __exit__ (context manager)
exc_type: Any = None
exc_value: Any = None
exc_val: Any = None
exc_tb: Any = None
traceback: Any = None
tb: Any = None

# Protocole Completer (prompt_toolkit)
complete_event: Any = None

# Référence pour Vulture (évite le warning "unused")
_ = (exc_type, exc_value, exc_val, exc_tb, traceback, tb, complete_event)
