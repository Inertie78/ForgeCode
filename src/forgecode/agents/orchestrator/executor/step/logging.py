# agents/orchestrator/executor/step/logging.py

"""Logging du step : avant, après, désérialisation du patch.

Responsabilité :
    - _log_context_before : logging de l'état du contexte avant dispatch
    - _log_patch_after    : logging de l'état du patch après dispatch
    - _deserialize_patch  : désérialisation JSON du patch
    - _log_patch_content  : logging du contenu d'un patch

Contrat :
    Les warnings liés à metadata["patch"] ne sont émis que pour les
    steps dont le contrat l'exige (cf. PATCH_PRODUCING_STEP_TYPES).

    Depuis Phase 5, `patch` peut être :
        - None : pas de patch pour ce step (cas légitime — ex:
          review auto-approuvé sans diff, write_file qui ne
          génère pas de patch, control step sans modification)
        - dict : patch désérialisé, exploitable
        - unified diff (str) : format légitime produit par
          generate_patch_from_instructions
        - autre type : bug (patch corrompu, patch LOST)

    On ne crie donc QUE sur les types inattendus.
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

from ..constants import PATCH_PRODUCING_STEP_TYPES

from .constants import PATCH_KEY

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _looks_like_unified_diff(text: str) -> bool:
    """Return True if `text` looks like a unified diff."""
    if not isinstance(text, str):
        return False
    stripped = text.lstrip()
    return (
        stripped.startswith("---")
        or stripped.startswith("+++")
        or stripped.startswith("@@")
        or stripped.startswith("diff --git")
    )


# ---------------------------------------------------------------------------
# PUBLIC
# ---------------------------------------------------------------------------

def _log_context_before(
    step_type: str,
    ctx: Any,
) -> None:
    """Log l'état du contexte avant exécution.

    Ne vérifie metadata["patch"] que pour les steps dont le contrat
    l'exige (cf. PATCH_PRODUCING_STEP_TYPES). Les autres steps
    (list, read, write_file, finish, edit, ast_edit...) n'ont pas
    cette obligation et ne doivent pas générer de faux positifs.

    Note : pour un step 'review', le patch est pré-généré par
    _pre_generate_patch APRÈS ce log (appelé dans executor.py
    avant le dispatch). Son absence ici est donc normale.
    """
    logger.info(f"🔍 [EXECUTOR] STEP START: {step_type}")
    logger.info(
        "🔍 [EXECUTOR] ctx.last_step: %s",
        getattr(ctx, "last_step", "MISSING"),
    )
    logger.info(
        "🔍 [EXECUTOR] ctx.last_result: %s",
        str(getattr(ctx, "last_result", "MISSING"))[:200],
    )

    metadata = getattr(ctx, "metadata", None)
    if not isinstance(metadata, dict):
        logger.warning("⚠️ ctx.metadata is missing or not a dict")
        return

    logger.info(
        "🔍 [EXECUTOR] ctx.metadata keys: %s",
        list(metadata.keys()),
    )

    if step_type not in PATCH_PRODUCING_STEP_TYPES:
        return

    if PATCH_KEY not in metadata:
        logger.debug(
            "🔧 [EXECUTOR] ctx.metadata has NO 'patch' key "
            "(normal — sera peuplé par _pre_generate_patch)"
        )
        return

    patch = _deserialize_patch(metadata)
    _log_patch_content(patch)


def _log_patch_after(
    step_type: str,
    ctx: Any,
) -> None:
    """Log l'état du patch après dispatch.

    Ne vérifie metadata["patch"] que pour les steps dont le contrat
    l'exige (cf. PATCH_PRODUCING_STEP_TYPES).
    """
    logger.info(
        "🔍 [EXECUTOR] After dispatch for %s",
        step_type,
    )

    metadata = getattr(ctx, "metadata", None)

    if not isinstance(metadata, dict):
        return

    logger.info(
        "🔍 [EXECUTOR] ctx.metadata keys after dispatch: %s",
        list(metadata.keys()),
    )

    if step_type not in PATCH_PRODUCING_STEP_TYPES:
        return

    if PATCH_KEY not in metadata:
        logger.warning(
            "⚠️ [EXECUTOR] patch LOST after dispatch!"
        )
        return

    patch = _deserialize_patch(metadata)

    # None = pas de patch pour ce step (cas légitime).
    if patch is None:
        logger.debug(
            "🔧 [EXECUTOR] No patch after dispatch "
            "(review auto-approved without patch — OK)"
        )
        return

    # Unified diff : format légitime (pas un dict, mais valide)
    if isinstance(patch, str) and _looks_like_unified_diff(patch):
        logger.debug(
            "🔍 [EXECUTOR] Patch is a unified diff after dispatch "
            "(length=%d)",
            len(patch),
        )
        return

    # Autre string : patch JSON non parsé (bug de format)
    if isinstance(patch, str):
        logger.debug(
            "🔍 [EXECUTOR] Patch is a string after dispatch "
            "(length=%d)",
            len(patch),
        )
        return

    # Autre type = patch corrompu, c'est un vrai bug.
    if not isinstance(patch, dict):
        logger.warning(
            "⚠️ [EXECUTOR] patch has unexpected type after dispatch "
            "(type=%s)",
            type(patch).__name__,
        )
        return

    logger.debug(
        "🔍 [EXECUTOR] patch still present after dispatch"
    )
    logger.debug(
        "🔍 [EXECUTOR] patch.path: %s",
        patch.get("path", "MISSING"),
    )


# ---------------------------------------------------------------------------
# PATCH (désérialisation + affichage)
# ---------------------------------------------------------------------------

def _deserialize_patch(
    metadata: dict[str, Any],
) -> Any:
    """Désérialise le patch s'il est stocké en string JSON.

    Retourne :
        - None si pas de patch (cas légitime)
        - dict si désérialisation OK ou déjà un dict
        - unified diff (str) si le patch est un diff (format légitime)
        - la valeur brute en cas d'échec de désérialisation
          (le warning est émis, mais on ne crashe pas)
    """
    patch = metadata.get(PATCH_KEY)

    # Cas normaux : pas de patch
    if patch is None or patch == "":
        return None

    # Déjà un dict : rien à désérialiser
    if isinstance(patch, dict):
        return patch

    # Unified diff : format légitime, pas de parsing JSON
    if isinstance(patch, str) and _looks_like_unified_diff(patch):
        logger.debug(
            "🔍 [EXECUTOR] Patch is a unified diff (not JSON)"
        )
        return patch

    # String JSON : parser
    if isinstance(patch, str):
        try:
            metadata[PATCH_KEY] = json.loads(patch)
            logger.debug(
                "🔍 [EXECUTOR] Deserialized patch in execute_step"
            )
            return metadata[PATCH_KEY]
        except (json.JSONDecodeError, TypeError) as exc:
            logger.warning(
                "⚠️ [EXECUTOR] Could not deserialize patch string: %s",
                exc,
            )
            return patch

    # Autre type : bug
    logger.warning(
        "⚠️ [EXECUTOR] Invalid patch type: %s",
        type(patch).__name__,
    )
    return patch


def _log_patch_content(patch: Any) -> None:
    """Log le contenu d'un patch.

    None = pas de patch (cas légitime) → log DEBUG.
    Unified diff = format légitime → log DEBUG.
    Autre non-dict = bug → log WARNING.
    """
    if patch is None:
        logger.debug(
            "🔧 [EXECUTOR] No patch content to log "
            "(auto-approved without patch)"
        )
        return

    # Unified diff : format légitime
    if isinstance(patch, str) and _looks_like_unified_diff(patch):
        logger.debug(
            "🔍 [EXECUTOR] Patch is a unified diff (length=%d)",
            len(patch),
        )
        return

    # Autre string : probablement un patch JSON non parsé
    if isinstance(patch, str):
        logger.debug(
            "🔍 [EXECUTOR] Patch is a string (length=%d)",
            len(patch),
        )
        return

    if not isinstance(patch, dict):
        logger.warning(
            "⚠️ [EXECUTOR] patch has unexpected type: %s",
            type(patch).__name__,
        )
        return

    logger.debug(
        "🔍 [EXECUTOR] ctx.metadata.patch keys: %s",
        list(patch.keys()),
    )
    logger.debug(
        "🔍 [EXECUTOR] ctx.metadata.patch.path: %s",
        patch.get("path", "MISSING"),
    )

    if patch.get("new_content"):
        preview = str(patch["new_content"])[:200]
        logger.debug(
            "🔍 [EXECUTOR] ctx.metadata.patch.new_content "
            "(preview): %s...",
            preview,
        )


__all__ = [
    "_log_context_before",
    "_log_patch_after",
    "_deserialize_patch",
    "_log_patch_content",
]
