# chat/core/chat_modes_pkg/_legacy_extraction.py

"""Extraction legacy (Timeline/Tools/Patch) depuis le texte brut.

Kept for backward compat with orchestrators that still emit
``[Timeline]`` / ``[Tools Used]`` / ``[Patch Diff]`` sections in
their text output.

Cette extraction est un fallback : elle n'est utilisée que si le
bus d'events ne fournit pas les informations (ancien format).
"""

from __future__ import annotations

from typing import Any


def extract_legacy_sections(text: str, ui_state: Any) -> None:
    """Extrait Timeline/Tools/Patch du texte brut (format legacy).

    Args:
        text: Texte brut retourné par l'orchestrateur.
        ui_state: UIState à mettre à jour.
    """
    if "[Timeline]" in text:
        timeline_section = (
            text.split("[Timeline]", 1)[1].split("---", 1)[0]
        )
        ui_state.timeline.events = [
            line.strip()
            for line in timeline_section.splitlines()
            if line.strip()
        ]

    if "[Tools Used]" in text:
        tools_section = (
            text.split("[Tools Used]", 1)[1].split("---", 1)[0]
        )
        tools_list = [
            tool.strip()
            for tool in tools_section.split(",")
            if tool.strip()
        ]
        ui_state.tools.used_tools = tools_list
        if tools_list:
            ui_state.tools.last_tool = tools_list[-1]

    if "[Patch Diff]" in text:
        diff_section = text.split("[Patch Diff]", 1)[1]
        ui_state.patch.diff = diff_section.strip()


__all__ = ["extract_legacy_sections"]
