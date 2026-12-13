# ADR-001 : Registre unifié de commandes (2 transports)

**Statut** : Accepté (2026-12-12)
**Décideur** : Équipe ForgeCode

## Contexte

ForgeCode avait 2 systèmes de commandes indépendants :
- `cli/commands/` (Typer, one-shot)
- `chat/tui/commands/` (SlashDispatcher, interactif)

Duplication : `memory`, `version`, `config` implémentés 2 fois.
Divergence : `forge --help` et `/help` listaient des choses différentes.

## Décision

**Un seul registre** (`forgecode.commands`) avec 2 transports
(`cli`, `tui`). Chaque commande est un `Command` unique avec
`transports: frozenset[{"cli", "tui"}]`.

## Justification

- **Source unique de vérité** : une implémentation par commande.
- **Extensible** : ajouter une commande = 1 handler + 1 spec.
- **Testable** : handlers en isolation, sans mock de transport.
- **`--help` et `/help` générés du même registre** (cohérence).

## Conséquences

- `commands/` = cœur (logique unifiée).
- `cli/app.py` et `chat/tui/app.py` = points d'entrée (consomment).
- `cli/commands/` legacy limité aux wrappers argparse (ADR-025).
- Migration incrémentale en 8 commits (ADR-008).
