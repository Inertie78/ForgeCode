# check_models.py

from __future__ import annotations

import asyncio
from typing import Any

import typer

from forgecode.models.core.bootstrap import load_models_from_config
from forgecode.models.core.model_manager import ModelManager
from forgecode.models.selection.scoring.selector import ModelSelector
from forgecode.models.selection.task_router import TaskRouter

app = typer.Typer(add_completion=False)

# ---------------------------------------------------------------------------
# HELP
# ---------------------------------------------------------------------------

def print_help() -> None:
    #Affiche les commandes disponibles.
    print("=== ForgeCode Model Tester ===")
    print("Commands:")
    print("  /list")
    print("  /load <name>")
    print("  /unload <name>")
    print("  /run <name> <prompt>")
    print("  /auto <prompt>")
    print("  /info <name>")
    print("  /exit")

# ---------------------------------------------------------------------------
# MODEL EXECUTION
# ---------------------------------------------------------------------------

def run_model(model: Any, prompt: str) -> Any:
    """
    Construit et exécute une requête sur un modèle.

    Le CLI reste synchrone, tandis que les modèles peuvent
    implémenter leur API de complétion en asynchrone.
    """
    request = model.build_request(
        system_prompt="Test",
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        tools=None,
        tool_choice=None,
    )

    return asyncio.run(model.complete(request))

# ---------------------------------------------------------------------------
# COMMAND HANDLERS
# ---------------------------------------------------------------------------

def handle_list(manager: ModelManager) -> None:
    """Affiche les modèles disponibles."""
    print("Models:", manager.list_models())

def handle_load(manager: ModelManager, command: str) -> None:
    """Charge un modèle."""
    name = command.removeprefix("/load ").strip()

    if not name:
        print("Usage: /load <name>")
        return

    try:
        manager.get(name)
        print(f"Loaded: {name}")
    except Exception as exc:
        print(f"Load failed: {exc}")


def handle_unload(manager: ModelManager, command: str) -> None:
    """Décharge un modèle."""
    name = command.removeprefix("/unload ").strip()

    if not name:
        print("Usage: /unload <name>")
        return

    try:
        manager.unload(name)
        print(f"Unloaded: {name}")
    except Exception as exc:
        print(f"Unload failed: {exc}")


def handle_info(manager: ModelManager, command: str) -> None:
    """Affiche les informations d'un modèle."""
    name = command.removeprefix("/info ").strip()

    if not name:
        print("Usage: /info <name>")
        return

    try:
        entry = manager.get_entry(name)
        print(entry)
    except Exception as exc:
        print(f"Info failed: {exc}")

def handle_run(manager: ModelManager, command: str) -> None:
    """Exécute un prompt sur un modèle précis."""
    parts = command.split(" ", 2)

    if len(parts) < 3:
        print("Usage: /run <name> <prompt>")
        return

    _, name, prompt = parts

    try:
        model = manager.get(name)
        result = run_model(model, prompt)

        print("Output:", result.text)

    except Exception as exc:
        print(f"Run failed: {exc}")

def handle_auto(manager: ModelManager, router: TaskRouter, command: str, ) -> None:
    """Sélectionne automatiquement un modèle puis exécute le prompt."""
    prompt = command.removeprefix("/auto ").strip()

    if not prompt:
        print("Usage: /auto <prompt>")
        return

    try:
        name = router.route(prompt)

        print(f"Auto-selected model: {name}")

        model = manager.get(name)
        result = run_model(model, prompt)

        print("Output:", result.text)

    except Exception as exc:
        print(f"Auto run failed: {exc}")


# ---------------------------------------------------------------------------
# COMMAND DISPATCH
# ---------------------------------------------------------------------------

def handle_command(manager: ModelManager, router: TaskRouter, command: str,) -> bool:
    """
    Traite une commande.

    Retourne False lorsque le programme doit quitter.
    """
    if command == "/list":
        handle_list(manager)
        return True

    if command.startswith("/load "):
        handle_load(manager, command)
        return True

    if command.startswith("/unload "):
        handle_unload(manager, command)
        return True

    if command.startswith("/info "):
        handle_info(manager, command)
        return True

    if command.startswith("/run "):
        handle_run(manager, command)
        return True

    if command.startswith("/auto "):
        handle_auto(manager, router, command)
        return True

    if command == "/exit":
        print("Bye.")
        return False

    print("Unknown command")
    return True


# ---------------------------------------------------------------------------
# INTERACTIVE LOOP
# ---------------------------------------------------------------------------

def interactive_loop(manager: ModelManager, router: TaskRouter,) -> None:
    """Lance la boucle interactive du terminal."""
    print_help()

    while True:
        try:
            command = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not command:
            continue

        if not handle_command(manager, router, command):
            break

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

@app.command()
def test() -> None:
    """Lance le terminal interactif de test des modèles ForgeCode."""
    manager = load_models_from_config("config/models.json")

    selector = ModelSelector(manager)
    router = TaskRouter(selector)

    interactive_loop(manager, router)

# ---------------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------------

if __name__ == "main":
    app()
