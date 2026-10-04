# agents/orchestrator/handlers/search/handler.py

"""
Handler SEARCH - Orchestrateur principal.

Ce module orchestre les 4 étapes du handler :
    1. Extraction des arguments
    2. Normalisation en dict[str, Any]
    3. Récupération du tool
    4. Exécution
    5. Formatage
"""

from __future__ import annotations

import dataclasses
from typing import Any

from pydantic import BaseModel

from .args_extractor import extract_search_args
from .executor import execute_search
from .result_formatter import format_search_result
from .tool_provider import get_search_tool


# ---------------------------------------------------------------------------
# NORMALISATION DES ARGUMENTS
# ---------------------------------------------------------------------------

def _normalize_search_args(args: Any) -> dict[str, Any]:
    """
    Normalise les arguments SEARCH en ``dict[str, Any]``.

    ``extract_search_args`` peut retourner :
        - un ``dict`` (cas le plus courant) ;
        - un modèle Pydantic (``SearchArgs``) ;
        - une dataclass ;
        - un objet simple exposant ``__dict__``.

    Cette fonction garantit qu'``execute_search`` et
    ``format_search_result`` reçoivent toujours un ``dict``.

    Args:
        args: Arguments bruts retournés par ``extract_search_args``.

    Returns:
        Un ``dict[str, Any]`` exploitable par les sous-modules.

    Raises:
        TypeError: si le type d'``args`` n'est pas supporté.
    """
    if isinstance(args, dict):
        return args

    if isinstance(args, BaseModel):
        return args.model_dump()

    if dataclasses.is_dataclass(args) and not isinstance(args, type):
        return dataclasses.asdict(args)

    if hasattr(args, "__dict__"):
        return dict(vars(args))

    raise TypeError(
        "Unsupported SEARCH args type: "
        f"{type(args).__name__!r}"
    )


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_search(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """
    Handler SEARCH.

    Orchestre les étapes :
        1. Extraction des arguments
        2. Normalisation en ``dict[str, Any]``
        3. Récupération du tool
        4. Exécution
        5. Formatage

    Args:
        orch: Orchestrateur.
        ctx: Contexte (non utilisé mais requis par l'interface).
        step: Step contenant les paramètres de recherche.
        meta: Métadonnées.

    Returns:
        Chaîne JSON contenant le résultat, ou un message d'erreur
        si l'extraction ou la récupération du tool a échoué.
    """
    # 1. Extraire les arguments
    args = extract_search_args(step)

    # ``extract_search_args`` peut signaler une erreur via une string.
    if isinstance(args, str):
        return args

    # 2. Normaliser en dict[str, Any] (fix pyright + robustesse runtime)
    try:
        args_dict = _normalize_search_args(args)
    except TypeError as exc:
        return f"SEARCH: invalid arguments ({exc})"

    # 3. Récupérer le tool
    tool = get_search_tool(orch)

    # ``get_search_tool`` peut signaler une erreur via une string.
    if isinstance(tool, str):
        return tool

    # 4. Exécuter
    result = await execute_search(tool, args_dict, meta)

    # 5. Formater
    return format_search_result(result, args_dict)
