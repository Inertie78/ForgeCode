# ADR-027 : `chat` avec `launch_tui` injecté

**Statut** : ❌ Rejeté (remplacé par ADR-030)

**Raison** : `chat` a des options Typer riches (`--mock-llm`, `-p`,
`--autonomous`). Le registre ne peut pas les exprimer. `chat` reste
legacy dans `cli/commands/chat.py`.

Voir ADR-030 pour la décision finale.
