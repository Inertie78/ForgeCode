# ADR-013 : `state` dans `CommandContext`

**Statut** : Accepté (2026-12-13)

## Contexte

Les commandes TUI (`status`, `mode`, `budget`) ont besoin d'accéder
à `UIState` (mode, budget, mémoire, follow). Les handlers du registre
reçoivent `ctx`, pas `tui`.

## Décision

Ajouter `state: Any` au Protocol `CommandContext` :
- `CliContext.state` → `None`
- `TuiContext.state` → `UIState` (délégué au renderer)

## Justification

- **Transport-agnostique** : le handler fait `ctx.state.mode = "react"`,
  pas `tui.state.mode = "react"`.
- **Défensif** : `if ctx.state is None: ctx.render("indisponible hors TUI"); return`.
- **Préserve ADR-002** : le handler reçoit un contexte, pas un `tui`.

## Conséquences

- `TuiRenderer` expose `state` (Protocol).
- `ChatTuiRenderer.state` → `tui.state`.
- 9 tests handlers (status, mode, budget) avec fake renderer.
