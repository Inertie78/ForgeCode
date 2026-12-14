# ADR-030 : `chat` reste legacy (lanceur, pas commande)

**Statut** : Accepté (2026-12-14)

## Contexte

`chat` est un point d'entrée vers la TUI (ou le mode headless).
Ses options (`--mock-llm`, `-p`, `--autonomous`, `--recall`,
`--allow-unknown-files`) sont des **options de lancement**, pas des
options de commande.

Le registre unifié (ADR-001) est conçu pour les **commandes**
(actions atomiques, args génériques). Il ne gère pas les options
typées par commande.

## Décision

`chat` reste dans `cli/commands/chat.py` (legacy Typer). Ses options
Typer sont préservées. Le registre ne contient pas `chat`.

## Justification

- `chat` n'est pas une commande, c'est un **lanceur**.
- Les options de lancement (`--mock-llm`, `-p`) sont **spécifiques**
  et **typées** (bool, str). Le registre ne les exprime pas.
- `forge --help` liste `chat` (via legacy).
- `forge chat --help` liste ses options (via Typer).
- **Seule exception** au principe « tout dans le registre ».

## Conséquence

- `cli/app.py` : `app.command(name="chat")(cmd_chat.chat)` (legacy).
- `commands/handlers/chat.py` supprimé.
- `commands/specs/chat.py` supprimé.
- `build_default_registry()` ne prend plus `launch_tui`.
- `chat` est dans `_LEGACY_COMMANDS` (tests).

## ADR remplacée

Remplace **ADR-027** (chat avec launch_tui injecté), rejetée.
