# commands/handlers/memory_long_term.py

"""Handler de la commande ``memory.long-term`` (CLI only).

Sous-commandes : stats, search, prune, clear, download-model.

Contrat du retriever (cf. ``cli/commands/memory.py``) :
    - ``retriever.count()`` → sync, int
    - ``retriever.search(query, top_k=N)`` → sync, ``list[SearchHit]``
    - ``retriever.forget(id)`` → sync, side-effect
    - ``retriever.clear()`` → sync, side-effect
    - ``SentenceEmbedder`` / ``VectorStore`` : classes sync

ADR-019 : CLI only (la mémoire vectorielle est un état persistant,
maintenance scriptable).
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Any

from forgecode.commands.context import CommandContext


def memory_long_term_handler(ctx: CommandContext, args: str) -> None:
    """Gère les sous-commandes ``memory long-term``."""
    parts = args.split(maxsplit=1)
    sub = parts[0] if parts else ""
    rest = parts[1] if len(parts) > 1 else ""

    if sub == "stats":
        _stats(ctx)
    elif sub == "search":
        _search(ctx, rest)
    elif sub == "prune":
        _prune(ctx, rest)
    elif sub == "clear":
        _clear(ctx, rest)
    elif sub == "download-model":
        _download_model(ctx)
    else:
        ctx.render(
            "usage: memory long-term stats|search <query>|prune|clear|download-model"
        )


# ----------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------


def _build_retriever_or_none(ctx: CommandContext) -> Any | None:
    """Construit un retriever (None + message si deps manquantes)."""
    try:
        from forgecode.core.embedding import SentenceEmbedder
        from forgecode.memory.config import MemoryConfig
        from forgecode.memory.retrieval import MemoryRetriever
        from forgecode.memory.vector_store import VectorStore

        config = MemoryConfig()
        embedder = SentenceEmbedder()
        store = VectorStore(config=config)

        if not embedder.is_available():
            ctx.render(
                "Error: SentenceEmbedder unavailable. "
                "Install with: pip install -e '.[semantic]'"
            )
            return None
        if not store.is_available():
            ctx.render(
                "Error: VectorStore unavailable. "
                "Install with: pip install -e '.[vector]'"
            )
            return None

        return MemoryRetriever(embedder=embedder, store=store)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"Error: {exc}")
        return None


def _format_hit(hit: Any, rank: int) -> str:
    sim = getattr(hit, "similarity", 0.0)
    meta = ", ".join(f"{k}={v}" for k, v in sorted(hit.metadata.items()))
    suffix = f"  [{meta}]" if meta else ""
    return f"{rank:>2}. {hit.id}  sim={sim:+.3f}{suffix}"


# ----------------------------------------------------------------------
# SOUS-COMMANDES
# ----------------------------------------------------------------------


def _stats(ctx: CommandContext) -> None:
    retriever = _build_retriever_or_none(ctx)
    if retriever is None:
        return
    try:
        count = retriever.count()
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"Error: {exc}")
        return
    ctx.render("Long-term memory available: yes")
    ctx.render(f"Documents stored         : {count}")


def _search(ctx: CommandContext, args: str) -> None:
    """Parse ``<query> [--top-k N]`` (option très simplifiée)."""
    if not args.strip():
        ctx.render("usage: memory long-term search <query> [--top-k N]")
        return
    # Parsing ultra-simple : --top-k N à la fin
    top_k = 5
    tokens = args.split()
    if "--top-k" in tokens:
        idx = tokens.index("--top-k")
        if idx + 1 < len(tokens) and tokens[idx + 1].isdigit():
            top_k = int(tokens[idx + 1])
            del tokens[idx:idx + 2]
    query = " ".join(tokens).strip()
    if not query:
        ctx.render("usage: memory long-term search <query> [--top-k N]")
        return

    retriever = _build_retriever_or_none(ctx)
    if retriever is None:
        return
    try:
        hits = retriever.search(query, top_k=top_k)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"Error: {exc}")
        return
    if not hits:
        ctx.render("No results.")
        return
    ctx.render(f"Top {len(hits)} result(s):")
    for i, hit in enumerate(hits, start=1):
        ctx.render(_format_hit(hit, i))


# forgecode/commands/handlers/memory_long_term.py (extrait modifié)

def _prune(ctx: CommandContext, args: str) -> None:
    """Parse ``--keep-last N`` ou ``--older-than N``."""
    try:
        keep_last, older_than = _parse_prune_args(args)
    except ValueError as exc:
        ctx.render(str(exc))
        return

    retriever = _build_retriever_or_none(ctx)
    if retriever is None:
        return

    try:
        to_delete = _compute_prune_ids_for(retriever, keep_last, older_than)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"Error: {exc}")
        return

    _apply_prune(ctx, retriever, to_delete)


def _parse_prune_args(args: str) -> tuple[int | None, int | None]:
    """Parse ``--keep-last N`` ou ``--older-than N``.

    Raises:
        ValueError: exactement une option requise.
    """
    keep_last: int | None = None
    older_than: int | None = None
    tokens = args.split()

    keep_last = _extract_int_opt(tokens, "--keep-last")
    older_than = _extract_int_opt(tokens, "--older-than")

    if (keep_last is None) == (older_than is None):
        raise ValueError(
            "Error: exactly one of --keep-last or --older-than is required."
        )
    return keep_last, older_than


def _extract_int_opt(tokens: list[str], name: str) -> int | None:
    """Extrait un entier optionnel ``--name N``."""
    if name not in tokens:
        return None
    idx = tokens.index(name)
    if idx + 1 < len(tokens) and tokens[idx + 1].isdigit():
        return int(tokens[idx + 1])
    return None


def _compute_prune_ids_for(
    retriever: Any,
    keep_last: int | None,
    older_than: int | None,
) -> list[str]:
    """Collecte les ids à supprimer."""
    pairs = retriever._store.list_ids()  # pylint: disable=protected-access
    return _compute_prune_ids(pairs, keep_last, older_than)


def _apply_prune(
    ctx: CommandContext,
    retriever: Any,
    to_delete: list[str],
) -> None:
    """Applique la suppression + rend le résultat."""
    if not to_delete:
        ctx.render("Nothing to prune.")
        return
    try:
        for item_id in to_delete:
            retriever.forget(item_id)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"Error: {exc}")
        return
    ctx.render(f"Pruned {len(to_delete)} document(s).")

def _compute_prune_ids(
    pairs: list[tuple[str, dict[str, Any]]],
    keep_last: int | None,
    older_than: int | None,
) -> list[str]:
    if keep_last is not None:
        ordered = sorted(
            pairs, key=lambda p: str(p[1].get("created_at") or p[0]), reverse=True
        )
        return [item_id for item_id, _ in ordered[keep_last:]]
    assert older_than is not None
    cutoff = datetime.now(timezone.utc) - timedelta(days=older_than)
    to_delete: list[str] = []
    for item_id, meta in pairs:
        created = meta.get("created_at")
        if created is None:
            continue
        try:
            ts = datetime.fromisoformat(str(created))
        except ValueError:
            continue
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts < cutoff:
            to_delete.append(item_id)
    return to_delete


def _clear(ctx: CommandContext, args: str) -> None:
    if "--yes" not in args.split() and "-y" not in args.split():
        ctx.render(
            "Refusing to clear without --yes. "
            "This deletes ALL long-term memory."
        )
        return
    retriever = _build_retriever_or_none(ctx)
    if retriever is None:
        return
    try:
        retriever.clear()
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"Error: {exc}")
        return
    ctx.render("Long-term memory cleared.")


def _download_model(ctx: CommandContext) -> None:
    os.environ["HF_HUB_OFFLINE"] = "0"
    try:
        from forgecode.core.embedding import SentenceEmbedder

        embedder = SentenceEmbedder()
        _ = embedder.embed(["warmup"])
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"Error: model download failed: {exc}")
        return
    ctx.render("Model downloaded and cached. Offline use is now possible.")
