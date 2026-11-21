# cli/commands/init.py

"""
Commande ``forgecode init`` — wizard d'initialisation de projet.

Crée ``.forgecode/config.json`` dans le projet courant avec les
réglages de base : workspace, mémoire, confirmations.

Le backend LLM n'est **pas** configuré ici : il est géré par
``config/settings.json`` et ``config/models.json``.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import typer
from rich.console import Console
from rich.prompt import Confirm, Prompt

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)
console = Console()

CONFIG_DIR = ".forgecode"
CONFIG_FILE = "config.json"

# Valeurs par défaut (utilisées par --yes et comme fallback)
DEFAULTS = {
    "workspace": "workspace",
    "memory_enabled": False,
    "confirmations_enabled": True,
}


@dataclass(frozen=True)
class InitConfig:
    """Configuration écrite par le wizard."""

    workspace: str
    memory_enabled: bool
    confirmations_enabled: bool


# ---------------------------------------------------------------------------
# Étapes du wizard (4 étapes)
# ---------------------------------------------------------------------------


def _step_workspace() -> str:
    """Étape 1/4 — choix du workspace."""
    console.print("\n[bold]1/4[/bold] Workspace")
    return Prompt.ask(
        "Dossier de travail (relatif au projet)",
        default=DEFAULTS["workspace"],
    )


def _step_memory() -> bool:
    """Étape 2/4 — mémoire long-terme."""
    console.print("\n[bold]2/4[/bold] Mémoire long-terme")
    return Confirm.ask(
        "Activer la mémoire long-terme (ChromaDB + SBERT) ?",
        default=DEFAULTS["memory_enabled"],
    )


def _step_confirmations() -> bool:
    """Étape 3/4 — confirmations utilisateur."""
    console.print("\n[bold]3/4[/bold] Confirmations")
    return Confirm.ask(
        "Demander confirmation avant chaque action risquée ?",
        default=DEFAULTS["confirmations_enabled"],
    )


def _step_summary(config: InitConfig) -> bool:
    """Étape 4/4 — résumé + confirmation d'écriture."""
    console.print("\n[bold]4/4[/bold] Résumé")
    console.print(f"  Workspace      : {config.workspace}")
    console.print(
        f"  Mémoire        : {'oui' if config.memory_enabled else 'non'}"
    )
    console.print(
        f"  Confirmations  : "
        f"{'oui' if config.confirmations_enabled else 'non'}"
    )
    return Confirm.ask("\nÉcrire cette configuration ?", default=True)


# ---------------------------------------------------------------------------
# Écriture
# ---------------------------------------------------------------------------


def _write_config(project_root: Path, config: InitConfig) -> Path:
    """Écrit ``.forgecode/config.json`` dans ``project_root``."""
    config_dir = project_root / CONFIG_DIR
    config_dir.mkdir(exist_ok=True)
    config_path = config_dir / CONFIG_FILE

    with config_path.open("w", encoding="utf-8") as file:
        json.dump(asdict(config), file, indent=2, ensure_ascii=False)
        file.write("\n")

    logger.info("Configuration écrite : %s", config_path)
    return config_path


# ---------------------------------------------------------------------------
# Point d'entrée Typer
# ---------------------------------------------------------------------------


def init(
    project_root: Path = typer.Argument(
        Path.cwd,
        help="Racine du projet (par défaut : dossier courant)",
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Mode non-interactif : applique les valeurs par défaut",
    ),
) -> None:
    """Prépare un projet pour ForgeCode (wizard 4 étapes)."""
    project_root = project_root.resolve()

    if not project_root.is_dir():
        console.print(
            f"[red]✗[/red] Dossier introuvable : {project_root}"
        )
        raise typer.Exit(code=1)

    config_path = project_root / CONFIG_DIR / CONFIG_FILE

    # Détection config existante
    if config_path.exists():
        console.print(
            f"[yellow]⚠[/yellow] Configuration existante : {config_path}"
        )
        if yes:
            console.print(
                "[dim]Mode --yes : écrasement avec les défauts[/dim]"
            )
        elif not Confirm.ask(
            "Écraser la configuration existante ?",
            default=False,
        ):
            console.print("Annulé.")
            raise typer.Exit(code=0)

    # Wizard ou défauts
    if yes:
        config = InitConfig(**DEFAULTS)
        console.print("[dim]Mode --yes : défauts appliqués[/dim]")
    else:
        config = InitConfig(
            workspace=_step_workspace(),
            memory_enabled=_step_memory(),
            confirmations_enabled=_step_confirmations(),
        )
        if not _step_summary(config):
            console.print("Annulé.")
            raise typer.Exit(code=0)

    # Écriture
    written = _write_config(project_root, config)
    console.print(f"\n[green]✓[/green] Configuration écrite : {written}")
    console.print("\nProchaines étapes :")
    console.print(
        "  • [cyan]forgecode doctor[/cyan] — vérifier l'environnement"
    )
    console.print(
        "  • [cyan]forgecode chat[/cyan] — démarrer une session"
    )
