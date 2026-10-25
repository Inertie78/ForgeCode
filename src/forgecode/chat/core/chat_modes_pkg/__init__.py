# chat/core/chat_modes_pkg/__init__.py

"""Package chat_modes — modes auto et normal pour ForgeCode.

Ce package regroupe les implémentations des modes de chat :

    - ``_summary_extraction`` : extraction des métadonnées depuis
      les events du ``AgentEventBus`` (fichiers, tools, review,
      erreurs, steps).
    - ``_summary_builder``    : construction du résumé structuré
      du dernier plan (header + lignes).
    - ``_legacy_extraction``  : extraction legacy ``[Timeline]`` /
      ``[Tools Used]`` / ``[Patch Diff]`` depuis le texte brut.
    - ``_auto_mode``          : ``handle_auto_mode`` (délègue à
      l'orchestrateur planner flow).
    - ``_normal_mode``        : ``handle_normal_mode`` (chat
      streaming simple, sans plan).

L'API publique est ré-exportée ici pour que les imports existants
continuent de fonctionner ::

    from forgecode.chat.core.chat_modes_pkg import handle_auto_mode
"""

from ._auto_mode import handle_auto_mode
from ._normal_mode import handle_normal_mode
from ._summary_builder import summarize_plan_result
from ._summary_extraction import (
    count_steps,
    extract_failure_details,
    extract_files_from_events,
    extract_review_verdict,
    extract_tools_from_events,
    get_plan_events,
)

__all__ = [
    "count_steps",
    "extract_failure_details",
    "extract_files_from_events",
    "extract_review_verdict",
    "extract_tools_from_events",
    "get_plan_events",
    "handle_auto_mode",
    "handle_normal_mode",
    "summarize_plan_result",
]
