# commands/handlers/repo_map.py

"""Handler de la commande ``repo-map`` (CLI only).

Génère une Repo Map compacte du projet, pondérée par centralité
(PageRank sur les imports).
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from forgecode.commands.context import CommandContext

OutputFormat = Literal["text", "json"]


def repo_map_handler(ctx: CommandContext, args: str) -> None:
    """Génère la Repo Map du projet (--format, --budget, --output)."""
    try:
        root, output_format, budget, output_path = _parse_args(args)
    except ValueError as exc:
        ctx.render(str(exc))
        return

    try:
        repo_map = _build_repo_map(root, budget)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur: {exc}")
        return

    rendered = _render(repo_map, output_format)
    _emit(ctx, rendered, output_path)


def _parse_args(
    args: str,
) -> tuple[str, OutputFormat, int, Path | None]:
    """Parse ``[root] [--format text|json] [--budget N] [--output FILE]``.

    Raises:
        ValueError: format ou budget invalide.
    """
    tokens = args.split()
    root = "."
    output_format: OutputFormat = "text"
    budget = 2000
    output_path: Path | None = None
    positional: list[str] = []

    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in ("--format", "-f") and i + 1 < len(tokens):
            output_format = _parse_format(tokens[i + 1])
            i += 2
        elif tok in ("--budget", "-b") and i + 1 < len(tokens):
            budget = _parse_budget(tokens[i + 1])
            i += 2
        elif tok in ("--output", "-o") and i + 1 < len(tokens):
            output_path = Path(tokens[i + 1])
            i += 2
        else:
            positional.append(tok)
            i += 1

    if positional:
        root = positional[0]
    return root, output_format, budget, output_path


def _parse_format(value: str) -> OutputFormat:
    """Valide et normalise le format.

    Raises:
        ValueError: format invalide.
    """
    if value not in ("text", "json"):
        raise ValueError(f"format invalide : {value} (text|json)")
    return value


def _parse_budget(value: str) -> int:
    """Valide le budget.

    Raises:
        ValueError: budget non entier ou non positif.
    """
    try:
        budget = int(value)
    except ValueError as exc:
        raise ValueError(f"budget invalide : {value!r} (entier positif)") from exc
    if budget <= 0:
        raise ValueError(f"budget invalide : {budget} (doit être > 0)")
    return budget


def _build_repo_map(root: str, budget: int):
    """Construit la Repo Map (import lazy)."""
    from forgecode.core.repo_map import RepoMapBuilder

    return RepoMapBuilder(root, budget_tokens=budget).build()


def _render(repo_map, output_format: OutputFormat) -> str:
    """Rend la Repo Map dans le format demandé."""
    from forgecode.core.repo_map import render_json, render_text

    if output_format == "json":
        return render_json(repo_map)
    return render_text(repo_map)


def _emit(
    ctx: CommandContext, rendered: str, output_path: Path | None
) -> None:
    """Écrit le rendu (fichier ou contexte)."""
    if output_path is not None:
        output_path.write_text(rendered, encoding="utf-8")
        ctx.render(f"repo map écrit dans {output_path}")
        return
    ctx.render(rendered)
