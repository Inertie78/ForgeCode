# ADR-027 : `chat` avec `launch_tui` injecté

**Statut** : Accepté (2026-12-13)

## Contexte

Migrer `chat` au registre crée un **cycle d'import** :
`commands.handlers.chat → chat.tui.app → commands` (via dispatch).

## Décision

**Factory** `make_chat_handler(launch_tui)` :
- Le handler reçoit `launch_tui` en injection.
- `launch_tui` est fourni par `cli/app.py` (qui a déjà `_launch_tui`).
- `specs/chat.py` expose `build_command(launch_tui)`.

## Justification

- **Zéro cycle** : `commands/handlers/chat.py` n'importe pas `chat.tui.app`.
- **Testable** : `make_chat_handler(mock_launcher)` pour tests.
- **Transport-agnostique** : `chat` est CLI-only, mais son handler
  ne connaît pas la TUI (juste `launch_tui`).

## Conséquences

- `build_default_registry(launch_tui=None)` : `chat` n'est pas
  enregistré si `launch_tui` absent.
- `cli/app.py` fait `build_default_registry(launch_tui=_launch_tui)`.
- **Pas de `# pylint: disable=cyclic-import`** nécessaire.
