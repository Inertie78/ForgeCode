# ADR-016 : `run_objective` dans `CommandContext`

**Statut** : Accepté (2026-13-13)

## Contexte

La commande `/run` lance un run autonome **dans la session TUI**
(streaming, feedback). Le handler reçoit `ctx`, pas `tui`.

## Décision

Ajouter `async run_objective(objective, mode)` au Protocol :
- `CliContext.run_objective` → `raise NotImplementedError("TUI only")`
- `TuiContext.run_objective` → `await renderer.run_objective(...)`
- `ChatTuiRenderer.run_objective` → `await tui._run_objective(...)`

## Justification

- **Pas de cast** : le handler fait `await ctx.run_objective(...)`
  sans caster `ctx` en `TuiContext`.
- **Défensif** : en CLI, `NotImplementedError` clair.
- **Cohérent ADR-013** : `state` + `run_objective` = API TUI complète.

## Conséquences

- `run` : `transports={"tui"}`.
- En CLI : `forge chat -p "..." --autonomous` (équivalent).
- `handlers/run.py` : `if not ctx.is_interactive(): render("TUI only"); return`.
