# agents/orchestrator/meta_keys.py

"""Clés du dictionnaire ``meta`` partagées entre modules.

Le ``meta`` d'un plan est un contrat inter-modules : il est écrit par
certains handlers, lu par d'autres, consommé par l'UI, et sérialisé
pour le debug. Toute clé qui traverse plus d'un module DOIT être
déclarée ici, jamais dupliquée en string littérale.

Règles :
    - Une clé n'est ajoutée ici que si elle est lue par au moins
      deux modules distincts.
    - Le nom de la constante suit ``META_<UPPER_SNAKE>``.
    - La valeur littérale est stable (contrat de sérialisation) :
      la renommer casserait les checkpoints et les replays.
"""

from __future__ import annotations


# Timeline des actions du plan (liste de strings lisibles).
# Écrite par les handlers (``base.py``, ``read/executor.py``),
# consommée par l'UI et les checkpoints.
META_TIMELINE: str = "timeline"

# Contenu lu par ``read_file``, indexé par path.
# Alimente le guard ``edit_file`` (``BaseEditTool._check_prior_read``)
# et est purgé après tout ``edit_file`` / ``write_file`` réussi.
META_LAST_READ_CONTENT: str = "last_read_content"

# Flag de déduplication de ``plan_completed`` (``executor/logger/_plan.py``).
# Posé par le premier des deux ``log_finish`` / ``log_complete`` ;
# le second est un no-op.
META_PLAN_COMPLETED_PUBLISHED: str = "plan_completed_published"


__all__ = [
    "META_TIMELINE",
    "META_LAST_READ_CONTENT",
    "META_PLAN_COMPLETED_PUBLISHED",
]
