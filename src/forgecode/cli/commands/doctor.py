# cli/commands/doctor.py

"""
Commande ``forgecode doctor`` — diagnostic de l'environnement.

Vérifie Python, venv, dépendances, extras, backend LLM, workspace,
mémoire et permissions sandbox.

En mode ``--json``, la sortie est **pure** : seuls les logs Rich
sont redirigés vers ``stderr``, et le JSON est émis sur ``stdout``.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from typing import Literal

import typer
from rich.console import Console
from rich.table import Table

from forgecode.core.config import get_settings
from forgecode.core.exceptions import SandboxError
from forgecode.core.logger import LoggerManager
from forgecode.sandbox.manager import SandboxManager

logger = LoggerManager.get_logger(__name__)
console = Console()

Status = Literal["ok", "warn", "fail"]


@dataclass(frozen=True)
class CheckResult:
    """Résultat d'un check individuel."""

    name: str
    status: Status
    message: str


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------


def _check_python() -> CheckResult:
    """Vérifie la version de Python (>= 3.11)."""
    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"

    if version < (3, 11):
        return CheckResult(
            name="Python",
            status="fail",
            message=f"Python {version_str} — 3.11+ requis",
        )
    if version >= (3, 13):
        return CheckResult(
            name="Python",
            status="warn",
            message=f"Python {version_str} — testé jusqu'à 3.12",
        )
    return CheckResult(
        name="Python",
        status="ok",
        message=f"Python {version_str}",
    )


def _check_venv() -> CheckResult:
    """Vérifie qu'un venv est actif."""
    if sys.prefix != sys.base_prefix:
        return CheckResult(
            name="Venv",
            status="ok",
            message=f"Actif : {sys.prefix}",
        )
    return CheckResult(
        name="Venv",
        status="warn",
        message="Aucun venv actif — recommandé",
    )


def _check_runtime_deps() -> CheckResult:
    """Vérifie que les dépendances runtime sont importables."""
    deps = [
        "typer",
        "rich",
        "pydantic",
        "pydantic_settings",
        "aiohttp",
        "aiofiles",
        "httpx",
        "numpy",
        "psutil",
        "tree_sitter",
        "platformdirs",
    ]
    missing = []
    for dep in deps:
        try:
            __import__(dep)
        except ImportError:
            missing.append(dep)

    if missing:
        return CheckResult(
            name="Dépendances runtime",
            status="fail",
            message=f"Manquantes : {', '.join(missing)}",
        )
    return CheckResult(
        name="Dépendances runtime",
        status="ok",
        message=f"{len(deps)} dépendances importables",
    )


def _check_extras() -> CheckResult:
    """Vérifie la présence des extras optionnels."""
    extras = {
        "sentence_transformers": "semantic",
        "chromadb": "memory",
        "rank_bm25": "ranking",
    }
    present: list[str] = []
    absent: list[str] = []
    for module, extra in extras.items():
        try:
            __import__(module)
            present.append(extra)
        except ImportError:
            absent.append(extra)

    if not present:
        return CheckResult(
            name="Extras",
            status="warn",
            message=f"Aucun extra installé (dispo : {', '.join(absent)})",
        )
    if absent:
        return CheckResult(
            name="Extras",
            status="ok",
            message=(
                f"Présents : {', '.join(present)} — "
                f"absents : {', '.join(absent)}"
            ),
        )
    return CheckResult(
        name="Extras",
        status="ok",
        message=f"Tous installés : {', '.join(present)}",
    )


def _check_llm() -> CheckResult:
    """Vérifie le backend LLM configuré."""
    settings = get_settings()
    provider = settings.model_provider
    model = settings.default_model

    if provider == "ollama":
        try:
            __import__("ollama")
            return CheckResult(
                name="Backend LLM",
                status="ok",
                message=f"ollama — modèle : {model}",
            )
        except ImportError:
            return CheckResult(
                name="Backend LLM",
                status="warn",
                message=(
                    "ollama configuré mais non installé "
                    "(pip install 'forgecode[ollama]')"
                ),
            )
    if provider == "llama_cpp":
        try:
            __import__("llama_cpp")
            return CheckResult(
                name="Backend LLM",
                status="ok",
                message=f"llama_cpp — modèle : {model}",
            )
        except ImportError:
            return CheckResult(
                name="Backend LLM",
                status="warn",
                message=(
                    "llama_cpp configuré mais non installé "
                    "(pip install 'forgecode[llama-cpp]')"
                ),
            )
    return CheckResult(
        name="Backend LLM",
        status="warn",
        message=f"Provider '{provider}' non reconnu",
    )


def _check_workspace() -> CheckResult:
    """Vérifie que le workspace existe et est accessible."""
    settings = get_settings()
    workspace = settings.workspace_dir

    if not workspace.exists():
        return CheckResult(
            name="Workspace",
            status="fail",
            message=f"Inexistant : {workspace}",
        )
    if not workspace.is_dir():
        return CheckResult(
            name="Workspace",
            status="fail",
            message=f"N'est pas un dossier : {workspace}",
        )
    return CheckResult(
        name="Workspace",
        status="ok",
        message=f"{workspace}",
    )


def _check_memory() -> CheckResult:
    """Vérifie que ChromaDB est initialisable."""
    try:
        __import__("chromadb")
    except ImportError:
        return CheckResult(
            name="Mémoire",
            status="warn",
            message=(
                "chromadb non installé "
                "(pip install 'forgecode[memory]')"
            ),
        )
    return CheckResult(
        name="Mémoire",
        status="ok",
        message="chromadb disponible",
    )


def _check_permissions() -> CheckResult:
    """Vérifie que SandboxManager fonctionne."""
    settings = get_settings()
    try:
        sandbox = SandboxManager(str(settings.workspace_dir))
    except Exception as exc:  # noqa: BLE001
        return CheckResult(
            name="Permissions",
            status="fail",
            message=f"Instanciation impossible : {exc}",
        )

    try:
        sandbox.resolve("../etc/passwd")
    except SandboxError:
        return CheckResult(
            name="Permissions",
            status="ok",
            message="SandboxManager opérationnel",
        )
    except Exception as exc:  # noqa: BLE001
        return CheckResult(
            name="Permissions",
            status="fail",
            message=f"Erreur inattendue : {exc}",
        )
    return CheckResult(
        name="Permissions",
        status="fail",
        message="Sandbox n'a pas bloqué '../etc/passwd'",
    )


# ---------------------------------------------------------------------------
# Rendu
# ---------------------------------------------------------------------------


_STATUS_STYLE = {
    "ok": "[green]✓[/green]",
    "warn": "[yellow]⚠[/yellow]",
    "fail": "[red]✗[/red]",
}


def _render_rich(
    results: list[CheckResult],
    out_console: Console | None = None,
) -> None:
    """Affiche les résultats dans un tableau Rich."""
    target = out_console or console
    table = Table(title="ForgeCode Doctor", show_lines=False)
    table.add_column("Statut", width=6)
    table.add_column("Check", style="cyan")
    table.add_column("Détail")

    for result in results:
        table.add_row(
            _STATUS_STYLE[result.status],
            result.name,
            result.message,
        )

    target.print(table)


def _render_json(results: list[CheckResult]) -> None:
    """Émet les résultats en JSON pur sur stdout."""
    payload = {
        "checks": [asdict(result) for result in results],
        "summary": {
            "ok": sum(1 for r in results if r.status == "ok"),
            "warn": sum(1 for r in results if r.status == "warn"),
            "fail": sum(1 for r in results if r.status == "fail"),
        },
    }
    typer.echo(json.dumps(payload, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------


def doctor(
    json_output: bool = typer.Option(
        False,
        "--json",
        help="Sortie JSON (machine-readable)",
    ),
) -> None:
    """Diagnostique l'environnement ForgeCode."""
    # Console qui écrit sur stderr en mode --json, stdout sinon.
    # En mode --json, typer.echo écrit le JSON sur stdout et
    # Rich n'écrit que sur stderr (pas de pollution).
    out_console = Console(stderr=json_output)

    results = [
        _check_python(),
        _check_venv(),
        _check_runtime_deps(),
        _check_extras(),
        _check_llm(),
        _check_workspace(),
        _check_memory(),
        _check_permissions(),
    ]

    if json_output:
        _render_json(results)
    else:
        _render_rich(results, out_console)

    if any(result.status == "fail" for result in results):
        raise typer.Exit(code=1)
