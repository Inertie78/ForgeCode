# tools/system/auto_refactor/splitter.py

"""
Génération du code refactoré à partir d'un pattern détecté.

Responsabilité :
    - Prendre un FunctionPattern splittable (produit par analyzer.py)
    - Générer le nouveau code de la fonction originale (guards + appel helper)
    - Générer le code du helper (corps déplacé)
    - Retourner une string prête à remplacer les lignes originales

Design :
    - Aucune écriture de fichier (fait par le tool en R3)
    - Aucune ré-analyse (le pattern fournit déjà tout)
    - Indentation calculée depuis le source original
    - Ne fait rien si le pattern n'est pas splittable

Périmètre v2 (dette #29-bis) :
    - Rendu "régions" : si pattern.regions est non vide, génère une
      fonction principale qui chaîne les appels `_check_N` + un helper
      par région
    - Chaque helper est self-contained (setup + guards)
    - Dette #29-ter : les régions dépendantes ne sont pas encore gérées
"""
from __future__ import annotations

from typing import Any

from .analyzer import FunctionPattern


# ============================================================================
# CONSTANTES
# ============================================================================

# Indentation Python standard
_INDENT = "    "


# ============================================================================
# API PUBLIQUE
# ============================================================================


def split_function(
    source: str,
    pattern: FunctionPattern,
) -> str | None:
    """
    Génère le code refactoré de la fonction.

    Args:
        source: code source complet du fichier (pour mesurer l'indent)
        pattern: pattern splittable

    Returns:
        Le nouveau code de la fonction + son helper (déjà indenté)
        OU None si le pattern n'est pas splittable.
    """
    if not pattern.is_splittable:
        return None

    # Mesurer l'indentation de la fonction originale
    func_indent = _detect_indentation(source, pattern.lineno)
    if func_indent is None:
        return None

    # Cas spécial : pattern "régions" (#29-bis)
    if pattern.regions:
        return _render_regions_split(pattern, func_indent)

    # Cas classique : guards + helper
    helper_name = _build_helper_name(pattern)
    is_bool_return = _is_bool_function(pattern)

    main_code = _render_main_function(
        pattern=pattern,
        helper_name=helper_name,
        indent=func_indent,
        is_bool=is_bool_return,
    )

    helper_code = _render_helper_function(
        pattern=pattern,
        helper_name=helper_name,
        indent=func_indent,
        is_bool=is_bool_return,
    )

    return main_code + "\n\n" + helper_code


# ============================================================================
# DÉTECTION D'INDENTATION
# ============================================================================


def _detect_indentation(source: str, lineno: int) -> str | None:
    """
    Détecte l'indentation de la ligne `lineno` (1-based).

    Returns:
        La string d'indentation (espaces), ou None si introuvable.
    """
    lines = source.splitlines()
    if lineno < 1 or lineno > len(lines):
        return None

    line = lines[lineno - 1]
    stripped = line.lstrip()

    # L'identation = tout ce qui précède le 1er caractère non blanc
    return line[: len(line) - len(stripped)]


# ============================================================================
# NOM DU HELPER
# ============================================================================


def _build_helper_name(pattern: FunctionPattern) -> str:
    """
    Construit le nom du helper.

    Règle :
        - Si retour booléen → "_<nom>_check"
        - Sinon → "_<nom>_impl"
    """
    suffix = "check" if _is_bool_function(pattern) else "impl"
    return f"_{pattern.name}_{suffix}"


def _is_bool_function(pattern: FunctionPattern) -> bool:
    """
    Détermine si la fonction retourne un booléen.

    Heuristique v1 : regarde le dernier statement de body_source.
    Si c'est `return True/False` ou similaire → booléen.
    """
    body = pattern.body_source.strip()
    if not body:
        return False

    # Récupérer la dernière ligne non vide
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not lines:
        return False
    last = lines[-1]

    # Cas simple : "return True" / "return False"
    if last in ("return True", "return False"):
        return True

    # Cas plus complexe : "return all(...)" / "return any(...)"
    if last.startswith("return ") and (
        "all(" in last or "any(" in last
    ):
        return True

    return False


# ============================================================================
# GÉNÉRATION DES FONCTIONS (cas classique : guards + helper)
# ============================================================================


def _render_main_function(
    pattern: FunctionPattern,
    helper_name: str,
    indent: str,
    is_bool: bool,
) -> str:
    """
    Génère le code de la fonction principale (guards + appel helper).
    """
    lines: list[str] = []

    # --- Signature ---
    lines.append(f"{indent}def {pattern.name}(self):")
    lines.append(f'{indent}{_INDENT}"""{"Refactored " + pattern.name}."""')

    # --- Guards ---
    for guard in pattern.guards:
        lines.append(f"{indent}{_INDENT}if {guard.test_src}:")
        lines.append(
            f"{indent}{_INDENT}{_INDENT}return {guard.return_src}"
        )

    # --- Appel du helper ---
    call_prefix = pattern.context.helper_call_prefix
    call = f"{call_prefix}{helper_name}()"

    if is_bool:
        lines.append(f"{indent}{_INDENT}return {call}")

    # --- Fin ---
    return "\n".join(lines)


def _render_helper_function(
    pattern: FunctionPattern,
    helper_name: str,
    indent: str,
    is_bool: bool,
) -> str:
    """
    Génère le code du helper (corps déplacé).
    """
    lines: list[str] = []

    # --- Signature ---
    lines.append(f"{indent}def {helper_name}(self):")
    lines.append(
        f'{indent}{_INDENT}"""Inner logic of {pattern.name}."""'
    )

    # --- Corps (ré-indenté) ---
    if pattern.body_source:
        body_lines = pattern.body_source.splitlines()
        for body_line in body_lines:
            if body_line.strip():
                lines.append(f"{indent}{_INDENT}{body_line}")

    # --- Fin ---
    return "\n".join(lines)


# ============================================================================
# RENDU PAR RÉGIONS (dette #29-bis)
# ============================================================================


def _render_region_main(
    pattern: FunctionPattern,
    indent: str,
    call_prefix: str,
    helper_names: list[str],
) -> list[str]:
    """Rend la fonction principale (appels chaînés des _check_N)."""
    lines: list[str] = []
    lines.append(f"{indent}def {pattern.name}(self):")
    lines.append(
        f'{indent}{_INDENT}"""Refactored {pattern.name}."""'
    )
    for hname in helper_names:
        lines.append(f"{indent}{_INDENT}if not {call_prefix}{hname}():")
        lines.append(f"{indent}{_INDENT}{_INDENT}return False")
    lines.append(f"{indent}{_INDENT}return True")
    return lines


def _append_source_block(
    lines: list[str],
    source: str,
    indent: str,
) -> None:
    """Ajoute un bloc de code source (multi-lignes) ré-indenté."""
    for src_line in source.splitlines():
        if src_line.strip():
            lines.append(f"{indent}{_INDENT}{src_line}")


def _render_one_region(
    region: Any,
    hname: str,
    index: int,
    pattern: FunctionPattern,
    indent: str,
) -> list[str]:
    """Rend un helper `_check_N` pour une région."""
    lines: list[str] = []
    lines.append("")
    lines.append(f"{indent}def {hname}(self):")
    lines.append(
        f'{indent}{_INDENT}"""Region {index + 1} of {pattern.name}."""'
    )

    for inherited_src in region.inherited_setups:
        _append_source_block(lines, inherited_src, indent)

    if region.setup_source:
        _append_source_block(lines, region.setup_source, indent)

    for guard in region.guards:
        lines.append(f"{indent}{_INDENT}if {guard.test_src}:")
        lines.append(
            f"{indent}{_INDENT}{_INDENT}return {guard.return_src}"
        )

    lines.append(f"{indent}{_INDENT}return True")
    return lines


def _render_regions_split(
    pattern: FunctionPattern,
    indent: str,
) -> str:
    """
    Rend la fonction principale + un helper `_check_N` par région.

    Structure :
        def <name>(self):
            if not self._check_1(): return False
            ...
            return True

        def _check_1(self):
            <setup hérités>
            <setup propre>
            if <guard 1.1>: return False
            ...
            return True

    Note dette #29-ter : les setups hérités (utilisés par une région
    mais définis dans une région antérieure) sont recalculés dans le
    helper. Ça peut introduire de la redondance mais garantit que
    chaque helper est exécutable indépendamment.
    """
    call_prefix = pattern.context.helper_call_prefix
    helper_names = [f"_check_{i + 1}" for i in range(len(pattern.regions))]

    lines = _render_region_main(
        pattern, indent, call_prefix, helper_names,
    )

    for i, (region, hname) in enumerate(
        zip(pattern.regions, helper_names)
    ):
        lines.extend(
            _render_one_region(region, hname, i, pattern, indent)
        )

    return "\n".join(lines)

__all__ = ["split_function"]
