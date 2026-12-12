# chat/tui/styles.py

"""Thème et helpers de dessin pour la TUI ForgeCode.

Contient :
  - STYLE : palette prompt_toolkit
  - term_width() : largeur utile réelle
  - _ft() : cast list[tuple] → FormattedText
  - _box_top / _box_bottom / _box_line : helpers de dessin
  - _separator() : ligne horizontale
"""
from __future__ import annotations

from typing import cast

from prompt_toolkit.application import get_app
from prompt_toolkit.formatted_text import (
    FormattedText,
    StyleAndTextTuples,
)
from prompt_toolkit.styles import Style
from wcwidth import wcswidth


STYLE = Style.from_dict({
    "transcript":     "bg:#1e1e1e #d4d4d4",
    "prompt":         "bg:#1e1e1e #ffffff",
    "hint":           "fg:#808080",
    "hint-alert":     "fg:#f0c000 bold",
    "statusbar":      "bg:#2d2d2d #ffffff",

    "user":           "fg:#4ec9b0 bold",
    "system":         "fg:#808080 italic",
    "border":         "fg:#606060",
    "border.plan":    "fg:#c586c0",
    "border.patch":   "fg:#569cd6",
    "border.success": "fg:#4ec9b0",
    "border.error":   "fg:#f48771",

    "title.plan":     "fg:#c586c0 bold",
    "title.patch":    "fg:#569cd6 bold",
    "title.success":  "fg:#4ec9b0 bold",
    "title.error":    "fg:#f48771 bold",

    "step.started":   "fg:#dcdcaa",
    "step.completed": "fg:#4ec9b0",
    "step.failed":    "fg:#f48771",
    "step.label":     "fg:#808080",

    "plan.num":       "fg:#808080",
    "plan.type":      "fg:#c586c0",
    "plan.tool":      "fg:#569cd6",
    "plan.desc":      "fg:#d4d4d4",

    "result.ok":      "fg:#4ec9b0 bold",
    "result.fail":    "fg:#f48771 bold",
    "label":          "fg:#808080",
    "value":          "fg:#d4d4d4",
    "command":        "fg:#569cd6 bold",
})


def term_width() -> int:
    """Largeur utile du terminal (colonnes), -4 pour marges + sécurité."""
    try:
        size = get_app().output.get_size()
        return max(40, size.columns - 4)
    except Exception:  # noqa: BLE001
        # Fallback hors contexte Application : shutil fait le job.
        import shutil
        try:
            cols = shutil.get_terminal_size((80, 24)).columns
        except Exception:
            cols = 80
        return max(40, cols - 4)


def _ft(items: list[tuple[str, str]]) -> FormattedText:
    """Caste une list[tuple[str,str]] en FormattedText (pour pyright)."""
    return FormattedText(cast(StyleAndTextTuples, items))


def _box_top(
    title: str,
    subtitle: str,
    border_style: str,
    title_style: str | None = None,
) -> list[tuple[str, str]]:
    """Ligne du haut : ┌─ [TITLE] ─...─ [SUB] ┐  (w colonnes exactement)."""
    w = term_width()
    title_part = f" {title} "
    sub_part = f" {subtitle} " if subtitle else ""
    ts = title_style or border_style

    # wcswidth : les emojis comptent 2 colonnes
    len_title = wcswidth(title_part)
    len_sub = wcswidth(sub_part)
    fill = max(0, w - 3 - len_title - len_sub)

    return [
        (border_style, "┌─"),
        (ts, title_part),
        (border_style, "─" * fill),
        (border_style, sub_part),
        (border_style, "┐"),
        ("", "\n"),
    ]


def _box_bottom(style: str) -> list[tuple[str, str]]:
    """Ligne du bas : └───...───┘  (w colonnes exactement)."""
    w = term_width()
    return [(style, "└" + "─" * (w - 2) + "┘"), ("", "\n")]


def _box_line(segments: list[tuple[str, str]], style: str) -> list[tuple[str, str]]:
    """Ligne de contenu : │ content... │  (w colonnes exactement, paddé)."""
    w = term_width()
    visible_len = sum(wcswidth(t) for _, t in segments)
    pad = max(0, w - 4 - visible_len)
    return [
        (style, "│ "),
        *segments,
        ("", " " * pad),
        (style, " │"),
        ("", "\n"),
    ]


def _separator() -> FormattedText:
    return FormattedText([
        ("class:border", "─" * term_width()),
        ("", "\n"),
    ])
