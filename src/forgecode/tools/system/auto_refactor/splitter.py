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
"""

from __future__ import annotations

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

    # Nom et type de helper
    helper_name = _build_helper_name(pattern)
    is_bool_return = _is_bool_function(pattern)

    # Code des 2 fonctions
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
# GÉNÉRATION DES FONCTIONS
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


__all__ = ["split_function"]
