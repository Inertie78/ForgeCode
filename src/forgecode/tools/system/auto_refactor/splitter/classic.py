# tools/system/auto_refactor/splitter/classic.py

"""Rendu du cas classique : guards + 1 helper (sans régions)."""

from __future__ import annotations

from ..analyzer import FunctionPattern
from .common import INDENT, build_helper_name, is_bool_function


def render_classic_split(
    pattern: FunctionPattern,
    indent: str,
) -> str:
    """
    Rend le cas classique : fonction principale + 1 helper.

    Utilisé quand le pattern n'a PAS de régions détectées mais
    qu'il est splittable via le pattern "guards + helper".
    """
    helper_name = build_helper_name(pattern)
    is_bool = is_bool_function(pattern)

    main_code = _render_main_function(
        pattern=pattern,
        helper_name=helper_name,
        indent=indent,
        is_bool=is_bool,
    )

    helper_code = _render_helper_function(
        pattern=pattern,
        helper_name=helper_name,
        indent=indent,
    )

    return main_code + "\n\n" + helper_code


# ---------------------------------------------------------------------------
# GÉNÉRATION
# ---------------------------------------------------------------------------


def _render_main_function(
    pattern: FunctionPattern,
    helper_name: str,
    indent: str,
    is_bool: bool,
) -> str:
    """Génère le code de la fonction principale (guards + appel helper)."""
    lines: list[str] = []

    lines.append(f"{indent}def {pattern.name}(self):")
    lines.append(f'{indent}{INDENT}"""{"Refactored " + pattern.name}."""')

    for guard in pattern.guards:
        lines.append(f"{indent}{INDENT}if {guard.test_src}:")
        lines.append(f"{indent}{INDENT}{INDENT}return {guard.return_src}")

    call_prefix = pattern.context.helper_call_prefix
    call = f"{call_prefix}{helper_name}()"

    if is_bool:
        lines.append(f"{indent}{INDENT}return {call}")

    return "\n".join(lines)


def _render_helper_function(
    pattern: FunctionPattern,
    helper_name: str,
    indent: str,
) -> str:
    """Génère le code du helper (corps déplacé)."""
    lines: list[str] = []

    lines.append(f"{indent}def {helper_name}(self):")
    lines.append(f'{indent}{INDENT}"""Inner logic of {pattern.name}."""')

    if pattern.body_source:
        for body_line in pattern.body_source.splitlines():
            if body_line.strip():
                lines.append(f"{indent}{INDENT}{body_line}")

    return "\n".join(lines)
