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

from typing import Any
import os
from datetime import datetime, timedelta, timezone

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
# SOUS-COMMANDES
# ----------------------------------------------------------------------


@memory_app.command("stats")
def stats() -> None:
    """Affiche les compteurs de la mémoire long-terme."""
    retriever = _build_retriever_or_die()
    count = retriever.count()
    typer.echo(f"Long-term memory available: yes")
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
    if (keep_last is None) == (older_than_days is None):
        typer.echo(
            "Error: exactly one of --keep-last or --older-than is required.",
            err=True,
        )
        raise typer.Exit(code=2)

    retriever = _build_retriever_or_die()
    pairs = retriever._store.list_ids()  # pylint: disable=protected-access

    to_delete: list[str] = []
    if keep_last is not None:
        # Tri par created_at si présent, sinon fallback sur l'id.
        # (uuid4 n'est pas chronologique, donc le fallback id est
        # arbitraire ; --older-than et --keep-last sont plus fiables
        # si metadata['created_at'] est renseigné à l'écriture.)
        def _sort_key(pair: tuple[str, dict[str, Any]]) -> str:
            meta = pair[1]
            created = meta.get("created_at")
            return str(created) if created is not None else pair[0]
        ordered = sorted(pairs, key=_sort_key, reverse=True)
        to_delete = [item_id for item_id, _ in ordered[keep_last:]]
    else:
        assert older_than_days is not None
        cutoff = datetime.now(timezone.utc) - timedelta(days=older_than_days)
        for item_id, meta in pairs:
            created = meta.get("created_at")
            if created is None:
                continue
            try:
                ts = datetime.fromisoformat(str(created))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            if ts < cutoff:
                to_delete.append(item_id)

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
