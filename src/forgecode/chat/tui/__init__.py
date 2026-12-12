# chat/tui/__init__.py

"""TUI ForgeCode (prompt_toolkit).

Modules :
  - app.py : ChatTUI + main()
  - styles.py : STYLE + helpers de dessin
  - layout/ : transcript, composer, status_bar
  - events/ : formatters, consumer
  - commands/ : dispatch

Voir docs/TUI.md pour la spec.
"""
from forgecode.chat.tui.app import ChatTUI

__all__ = ["ChatTUI"]
