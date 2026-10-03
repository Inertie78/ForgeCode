# agents/orchestrator/patch_pipeline/generator/extractor.py

from __future__ import annotations

from typing import Any


def _extract_from_dict(
    source: dict[str, Any],
    patch: str | None,
    source_hash: Any,
    target_hash: Any,
) -> tuple[str | None, Any, Any]:
    """
    Extrait patch et hashes depuis un dict de réponse LLM.
    """
    nested = source.get("metadata")
    if isinstance(nested, dict):
        if not patch:
            patch = nested.get("patch")
        if source_hash is None:
            source_hash = nested.get("source_hash")
        if target_hash is None:
            target_hash = nested.get("target_hash")

    if not patch:
        patch = source.get("patch")
    if not patch:
        patch = source.get("output")
    if source_hash is None:
        source_hash = source.get("source_hash")
    if target_hash is None:
        target_hash = source.get("target_hash")

    return patch, source_hash, target_hash


def extract_patch_and_hashes(
    gen: Any,
) -> tuple[str | None, Any, Any]:
    """
    Extrait (patch, source_hash, target_hash) depuis un résultat
    de tool de génération, que ce soit un objet ou un dict.
    """
    patch: str | None = None
    source_hash: Any = None
    target_hash: Any = None

    # 1. Objet avec attributs
    metadata = getattr(gen, "metadata", None)
    output = getattr(gen, "output", None)

    if isinstance(metadata, dict):
        patch = metadata.get("patch")
        source_hash = metadata.get("source_hash")
        target_hash = metadata.get("target_hash")

    if not patch and isinstance(output, str):
        patch = output

    # 2. Dict direct
    if isinstance(gen, dict):
        patch, source_hash, target_hash = _extract_from_dict(
            gen, patch, source_hash, target_hash,
        )

    return patch, source_hash, target_hash


def validate_generation_result(gen: Any) -> str | None:
    """
    Vérifie le champ success/error d'un résultat de génération.

    Retourne un message d'erreur si la génération a échoué,
    None sinon.
    """
    success = getattr(gen, "success", None)
    if success is False:
        error = getattr(gen, "error", None)
        return str(error) if error else "Patch generation tool failed"

    return None
