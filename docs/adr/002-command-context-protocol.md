# ADR-002 : `CommandContext` Protocol

**Statut** : Accepté (2026-12-12)

## Contexte

Les handlers doivent être **transport-agnostiques** : ils ne doivent
pas connaître `typer`, `rich`, `prompt_toolkit` ou `ChatTUI`.

## Décision

`CommandContext` est un **Protocol** (structural typing) exposant :
- `state` : état de session (`UIState` en TUI, `None` en CLI)
- `render(text)` : affichage
- `confirm(prompt)` : confirmation
- `is_interactive()` : `True` en TUI, `False` en CLI
- `run_objective(objective, mode)` : TUI only

## Justification

- **Testabilité** : un fake trivial (5 lignes) suffit pour tester un handler.
- **Découplage** : `forgecode.commands` ne dépend d'aucun framework.
- **Adapter pattern** : `CliContext` (Typer) et `TuiContext` (Rich) implémentent le Protocol.

## Conséquences

- Les handlers font `ctx.render(...)`, jamais `print(...)` ou `typer.echo(...)`.
- `CliContext(echo=typer.echo)` (injection) au branchement CLI.
- `TuiContext(renderer=ChatTuiRenderer(tui))` au branchement TUI.
