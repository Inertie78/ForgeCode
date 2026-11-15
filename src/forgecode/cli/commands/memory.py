# cli/commands/memory.py

"""Commandes ``forge memory`` — inspection et maintenance de la
mémoire long-terme.

Sous-commandes :
    - ``stats``           → compteurs (total, disponible)
    - ``search <query>``  → recherche top-k
    - ``prune``           → suppression ciblée (--keep-last / --older-than)
    - ``clear``           → vidage complet (--yes obligatoire)
    - ``download-model``  → pré-téléchargement du modèle SBERT

Décisions structurantes (voir ``docs/suivi/bloc_7/chantier_4.md``) :

- **D-MGR-7** : 5 sous-commandes exposées.
- **D-MGR-8** : ``prune`` explicite (pas de purge automatique).
  ``clear`` exige ``--yes``.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any

import typer

from forgecode.core.embedding import SentenceEmbedder
from forgecode.memory.config import MemoryConfig
from forgecode.memory.retrieval import MemoryRetriever
from forgecode.memory.vector_store import VectorStore

memory_app = typer.Typer(
    name="memory",
    help="Inspecte et maintient la mémoire long-terme.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode=None,
)


# ----------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------


def _build_retriever_or_die() -> MemoryRetriever:
    """Construit un retriever depuis la config par défaut.

    Exits avec code 1 et message actionnable si les deps manquent.
    """
    config = MemoryConfig()
    embedder = SentenceEmbedder()
    store = VectorStore(config=config)

    if not embedder.is_available():
        typer.echo(
            "Error: SentenceEmbedder unavailable. "
            "Install with: pip install -e '.[semantic]'",
            err=True,
        )
        raise typer.Exit(code=1)
    if not store.is_available():
        typer.echo(
            "Error: VectorStore unavailable. "
            "Install with: pip install -e '.[vector]'",
            err=True,
        )
        raise typer.Exit(code=1)

    return MemoryRetriever(embedder=embedder, store=store)


def _format_hit(hit, rank: int) -> str:
    """Formate un ``SearchHit`` pour l'affichage CLI."""
    sim = hit.similarity
    meta = ", ".join(f"{k}={v}" for k, v in sorted(hit.metadata.items()))
    suffix = f"  [{meta}]" if meta else ""
    return f"{rank:>2}. {hit.id}  sim={sim:+.3f}{suffix}"


# ----------------------------------------------------------------------
# PRUNE — helpers (découpés pour xenon ≤ B)
# ----------------------------------------------------------------------


def _validate_prune_args(
    keep_last: int | None,
    older_than_days: int | None,
) -> None:
    """Exactement une des deux options doit être fournie."""
    if (keep_last is None) == (older_than_days is None):
        typer.echo(
            "Error: exactly one of --keep-last or --older-than is required.",
            err=True,
        )
        raise typer.Exit(code=2)


def _sort_key(pair: tuple[str, dict[str, Any]]) -> str:
    """Clé de tri : created_at si présent, sinon l'id (fallback)."""
    meta = pair[1]
    created = meta.get("created_at")
    return str(created) if created is not None else pair[0]


def _prune_by_keep_last(
    pairs: list[tuple[str, dict[str, Any]]],
    keep_last: int,
) -> list[str]:
    """Retourne les ids à supprimer en gardant les N plus récents."""
    ordered = sorted(pairs, key=_sort_key, reverse=True)
    return [item_id for item_id, _ in ordered[keep_last:]]


def _parse_created_at(meta: dict[str, Any]) -> datetime | None:
    """Parse metadata['created_at'] en datetime UTC, ou None."""
    created = meta.get("created_at")
    if created is None:
        return None
    try:
        ts = datetime.fromisoformat(str(created))
    except ValueError:
        return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts


def _prune_by_older_than(
    pairs: list[tuple[str, dict[str, Any]]],
    older_than_days: int,
) -> list[str]:
    """Retourne les ids dont created_at est plus vieux que N jours."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=older_than_days)
    to_delete: list[str] = []
    for item_id, meta in pairs:
        ts = _parse_created_at(meta)
        if ts is not None and ts < cutoff:
            to_delete.append(item_id)
    return to_delete


def _collect_prune_ids(
    retriever: MemoryRetriever,
    keep_last: int | None,
    older_than_days: int | None,
) -> list[str]:
    """Collecte les ids à supprimer selon l'option fournie."""
    pairs = retriever._store.list_ids()  # pylint: disable=protected-access
    if keep_last is not None:
        return _prune_by_keep_last(pairs, keep_last)
    assert older_than_days is not None
    return _prune_by_older_than(pairs, older_than_days)


# ----------------------------------------------------------------------
# SOUS-COMMANDES
# ----------------------------------------------------------------------


@memory_app.command("stats")
def stats() -> None:
    """Affiche les compteurs de la mémoire long-terme."""
    retriever = _build_retriever_or_die()
    count = retriever.count()
    typer.echo("Long-term memory available: yes")
    typer.echo(f"Documents stored         : {count}")


@memory_app.command("search")
def search(
    query: str = typer.Argument(..., help="Texte de requête."),
    top_k: int = typer.Option(5, "--top-k", "-k", min=1, help="Nombre de résultats."),
) -> None:
    """Recherche sémantique top-k."""
    retriever = _build_retriever_or_die()
    hits = retriever.search(query, top_k=top_k)

    if not hits:
        typer.echo("No results.")
        return

    typer.echo(f"Top {len(hits)} result(s):")
    for i, hit in enumerate(hits, start=1):
        typer.echo(_format_hit(hit, i))


@memory_app.command("prune")
def prune(
    keep_last: int | None = typer.Option(
        None, "--keep-last", min=0,
        help="Conserve les N entrées les plus récentes (tri par id).",
    ),
    older_than_days: int | None = typer.Option(
        None, "--older-than", min=1,
        help="Supprime les entrées dont metadata['created_at'] est plus vieux que N jours.",
    ),
) -> None:
    """Supprime des entrées de manière explicite.

    Exactement une des deux options est requise.
    """
    _validate_prune_args(keep_last, older_than_days)
    retriever = _build_retriever_or_die()
    to_delete = _collect_prune_ids(retriever, keep_last, older_than_days)

    if not to_delete:
        typer.echo("Nothing to prune.")
        return

    for item_id in to_delete:
        retriever.forget(item_id)
    typer.echo(f"Pruned {len(to_delete)} document(s).")


@memory_app.command("clear")
def clear(
    yes: bool = typer.Option(False, "--yes", "-y", help="Confirme le vidage."),
) -> None:
    """Vide toute la mémoire long-terme."""
    if not yes:
        typer.echo(
            "Refusing to clear without --yes. "
            "This deletes ALL long-term memory.",
            err=True,
        )
        raise typer.Exit(code=1)

    retriever = _build_retriever_or_die()
    retriever.clear()
    typer.echo("Long-term memory cleared.")


@memory_app.command("download-model")
def download_model() -> None:
    """Pré-télécharge le modèle SBERT pour un usage offline ultérieur."""
    os.environ["HF_HUB_OFFLINE"] = "0"

    try:
        embedder = SentenceEmbedder()
        _ = embedder.embed(["warmup"])
    except Exception as exc:  # noqa: BLE001 - on veut un message actionnable
        typer.echo(f"Error: model download failed: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo("Model downloaded and cached. Offline use is now possible.")
