# Architecture `forgecode.commands`

## Vue d'ensemble
'''
┌─────────────────────────────────────────────────────────────┐
│ forgecode/commands/ │
│ │
│ ┌───────────────────────────────────────────────────┐ │
│ │ command.py Command (frozen dataclass) │ │
│ │ context.py CommandContext (Protocol) │ │
│ │ registry.py CommandRegistry │ │
│ └───────────────────────────────────────────────────┘ │
│ │
│ ┌───────────────────────────────────────────────────┐ │
│ │ handlers/ Logique métier (fonctions pures) │ │
│ │ version.py → version_handler(ctx, args) │ │
│ │ config.py → config_handler(ctx, args) │ │
│ │ doctor.py → doctor_handler(ctx, args) │ │
│ │ ... │ │
│ └───────────────────────────────────────────────────┘ │
│ │
│ ┌───────────────────────────────────────────────────┐ │
│ │ specs/ Manifestes (déclaratifs) │ │
│ │ version.py → COMMAND = Command(...) │ │
│ │ config.py → COMMAND = Command(...) │ │
│ │ ... │ │
│ └───────────────────────────────────────────────────┘ │
│ │
│ ┌───────────────────────────────────────────────────┐ │
│ │ adapters/ Implémentations de CommandContext │ │
│ │ cli.py → CliContext (Typer) │ │
│ │ tui.py → TuiContext, ChatTuiRenderer │ │
│ └───────────────────────────────────────────────────┘ │
│ │
└─────────────────────────────────────────────────────────────┘
▲ ▲
│ │
┌──────┴──────┐ ┌───────┴───────┐
│ cli/app.py │ │ chat/tui/app │
│ (Typer) │ │ (prompt_tool) │
└─────────────┘ └───────────────┘
'''
---

## Rôles

| Dossier | Rôle | Ne doit **jamais** contenir |
|---|---|---|
| `command.py` | Dataclass `Command` immuable | Logique métier |
| `context.py` | Protocol `CommandContext` | Implémentation |
| `registry.py` | `CommandRegistry` (index + alias) | Logique métier |
| `handlers/` | Logique métier des commandes | I/O framework |
| `specs/` | Manifestes (`COMMAND = Command(...)`) | Logique métier |
| `adapters/` | Implémentations de `CommandContext` | Logique métier |

## Comment ajouter une commande

1. **Créer** `handlers/<nom>.py` :
    ```python
        def mycmd_handler(ctx: CommandContext, args: str) -> None:
            ctx.render(f"Hello, {args}!")
    ```

2. **Créer** specs/<nom>.py :
    ```python
        from .handlers.mycmd import mycmd_handler
        COMMAND = Command(
            name="mycmd",
            summary="Mon handler",
            transports=frozenset({"cli", "tui"}),
            handler=mycmd_handler,
            )
    ```

3. **Ajouter** dans specs/__init__.py :
    ```python
        from . import mycmd
    ```

4. **Ajouter** dans commands/__init__.py (boucle build_default_registry) :
    ```python
        specs.mycmd,
    ```

5. **Tester** dans tests/commands/handlers/test_mycmd.py.
