# agents/specialized/reviewer/signals/result_signals.py

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------
# Parsing
# ---------------------------------------------------------

def parse_last_result(last_result: Any) -> dict[str, Any] | None:
    """Parse last_result en dict. None si échec."""
    if not isinstance(last_result, str):
        return None

    try:
        data = json.loads(last_result)
    except (json.JSONDecodeError, TypeError):
        return None

    if isinstance(data, dict):
        return data

    return None


# ---------------------------------------------------------
# Signaux (chacun retourne str | None : la raison d'auto-approve)
# ---------------------------------------------------------

def _signal_patch_accepted(last_result: Any) -> str | None:
    if isinstance(last_result, str) and "PATCH ACCEPTED" in last_result:
        return "Auto-approving PATCH ACCEPTED result"
    return None


def _signal_delete_file(data: dict[str, Any]) -> str | None:
    # delete_file : file not found
    if (
        data.get("success") is False
        and "File not found" in str(data.get("error", ""))
    ):
        return "Auto-approving delete_file (file not found)"

    # delete_file : succès
    if (
        data.get("success") is True
        and "File deleted" in str(data.get("message", ""))
    ):
        return "Auto-approving delete_file success"

    return None


def _signal_project_tools(data: dict[str, Any]) -> str | None:
    output = data.get("output", {})
    if not isinstance(output, dict):
        output = {}

    if "total_files" in output:
        return "Auto-approving summarize_project result"
    if "dependencies" in output:
        return "Auto-approving analyze_dependencies result"
    if "architecture" in output or "structure" in output:
        return "Auto-approving generate_architecture result"
    if "symbol" in output or "symbol" in data:
        return "Auto-approving find_symbol result"

    return None


def _signal_file_creation(data: dict[str, Any]) -> str | None:
    # write_file : auto-approve seulement si le fichier n'existait
    # pas avant (création). Si le fichier existait déjà (écrasement),
    # on laisse passer pour une review LLM réelle (dette #21).
    if (
        data.get("success") is True
        and "File written" in str(data.get("message", ""))
    ):
        existed_before = bool(data.get("existed_before", False))
        if existed_before:
            logger.info(
                "🔍 [REVIEWER] write_file overwrote existing file — "
                "no auto-approve, LLM review required"
            )
            return None
        return "Auto-approving write_file (new file)"

    if (
        data.get("success") is True
        and "Directory created" in str(data.get("message", ""))
    ):
        return "Auto-approving directory creation"

    return None


# ---------------------------------------------------------
# Orchestrateur
# ---------------------------------------------------------

_SIGNALS = (
    _signal_delete_file,
    _signal_project_tools,
    _signal_file_creation,
)


def detect_auto_approve_signal(last_result: Any) -> str | None:
    """
    Cherche un signal d'auto-approbation dans last_result.

    Retourne la raison si trouvée, None sinon.
    """
    # Signal texte rapide
    patch_signal = _signal_patch_accepted(last_result)
    if patch_signal:
        return patch_signal

    # Parsing
    data = parse_last_result(last_result)
    if data is None:
        return None

    for signal in _SIGNALS:
        reason = signal(data)
        if reason:
            return reason

    return None
