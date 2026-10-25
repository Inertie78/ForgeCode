# tools/system/auto_refactor/splitter/regions.py

"""Rendu du pattern "régions" avec setups partagés en paramètres.

Optimisation #29-ter :
    - Les setups hérités sont calculés UNE SEULE FOIS dans la
      fonction principale et passés en paramètres aux helpers.
    - Zéro duplication entre helpers.
    - Chaque helper reste testable indépendamment (params explicites).
"""

from __future__ import annotations

from typing import Any

import builtins

from ..analyzer import FunctionPattern
from .common import (
    INDENT,
    extract_param_names,
    extract_param_names_ordered,
    region_used_names,
)


def render_regions_split(
    pattern: FunctionPattern,
    indent: str,
) -> str:
    """
    Rend la fonction principale + un helper `_check_N` par région.

    Structure :
        def <name>(self):
            <setup partagé 1>
            <setup partagé 2>
            if not self._check_1(...): return False
            if not self._check_2(...): return False
            ...
            return True

        def _check_1(self, ...):
            <setup propre (si non partagé)>
            if <guard>: return False
            ...
            return True
    """
    call_prefix = pattern.context.helper_call_prefix
    helper_names = [f"_check_{i + 1}" for i in range(len(pattern.regions))]

    # 1. Attribuer chaque setup à la première région qui en a besoin
    assignments = _assign_setups_to_regions(pattern)

    # 2. Calculer les paramètres de chaque helper
    params_per_helper: dict[int, list[str]] = {}
    for i, region in enumerate(pattern.regions):
        params_per_helper[i] = _compute_params_for_region(
            region, pattern, i, assignments,
        )

    # 3. Identifier les setups remontés (= dans assignments)
    remonted_setups: set[str] = set()
    for setups in assignments.values():
        remonted_setups.update(setups)

    # 4. Rendre la fonction principale
    lines = _render_region_main(
        pattern, indent, call_prefix, helper_names,
        assignments, params_per_helper,
    )

    # 5. Rendre chaque helper
    for i, (region, hname) in enumerate(
        zip(pattern.regions, helper_names)
    ):
        setup_removed = (
            bool(region.setup_source)
            and region.setup_source in remonted_setups
        )
        lines.extend(
            _render_one_region(
                region, hname, i, pattern, indent,
                params_per_helper[i], setup_removed,
            )
        )

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# ATTRIBUTION DES SETUPS
# ---------------------------------------------------------------------------


def _all_remonted_setups(pattern: FunctionPattern) -> set[str]:
    """Retourne l'ensemble des setups hérités (à remonter)."""
    all_inherited: set[str] = set()
    for region in pattern.regions:
        all_inherited.update(region.inherited_setups)
    return all_inherited


def _assign_setups_to_regions(
    pattern: FunctionPattern,
) -> dict[int, list[str]]:
    """
    Attribue chaque setup (propre ou hérité) à la PREMIÈRE région
    qui en a besoin, dans la fonction principale.

    - Les setups hérités : première région où ils apparaissent
      dans `inherited_setups`.
    - Les setups propres hérités ailleurs : remontés.
    - Les setups propres NON hérités : restent dans le helper.

    Returns:
        dict {index_region: [setup_src, ...]} — setups à calculer
        AVANT l'appel du helper de cette région.
    """
    all_inherited = _all_remonted_setups(pattern)

    assignments: dict[int, list[str]] = {
        i: [] for i in range(len(pattern.regions))
    }
    seen: set[str] = set()

    for i, region in enumerate(pattern.regions):
        # D'abord les setups hérités (ordre topologique)
        for setup_src in region.inherited_setups:
            if setup_src not in seen:
                assignments[i].append(setup_src)
                seen.add(setup_src)

        # Ensuite le setup propre, s'il est hérité ailleurs
        if region.setup_source and region.setup_source in all_inherited:
            if region.setup_source not in seen:
                assignments[i].append(region.setup_source)
                seen.add(region.setup_source)

    return assignments


# ---------------------------------------------------------------------------
# CALCUL DES PARAMÈTRES
# ---------------------------------------------------------------------------

def _collect_remonted_names(
    assignments: dict[int, list[str]],
    index: int,
) -> set[str]:
    """Collecte les noms bound par les setups remontés (≤ index)."""
    remonted_names: set[str] = set()
    for i in range(index + 1):
        for setup_src in assignments.get(i, []):
            remonted_names |= extract_param_names(setup_src)
    return remonted_names

def _is_setup_removed(region: Any, pattern: FunctionPattern) -> bool:
    """True si le setup de la région a été remonté."""
    all_remonted = _all_remonted_setups(pattern)
    return bool(region.setup_source) and region.setup_source in all_remonted

def _collect_locally_bound(region: Any, setup_removed: bool) -> set[str]:
    """Collecte les noms définis localement (setup propre non remonté)."""
    if not region.setup_source or setup_removed:
        return set()
    return extract_param_names(region.setup_source)

def _order_params(
    params: set[str],
    assignments: dict[int, list[str]],
    index: int,
) -> list[str]:
    """Ordonne les params selon l'ordre d'apparition dans les setups."""
    ordered: list[str] = []
    for i in range(index + 1):
        for setup_src in assignments.get(i, []):
            for name in extract_param_names_ordered(setup_src):
                if name in params and name not in ordered:
                    ordered.append(name)
    return ordered

def _compute_params_for_region(
    region: Any,
    pattern: FunctionPattern,
    index: int,
    assignments: dict[int, list[str]],
) -> list[str]:
    """Calcule la liste des paramètres à passer à un helper."""
    # 1. Noms bound par les setups remontés
    remonted_names = _collect_remonted_names(assignments, index)

    # 2. Setup propre remonté ?
    setup_removed = _is_setup_removed(region, pattern)

    # 3. Noms utilisés par la région
    used_names = region_used_names(region, setup_removed=setup_removed)

    # 4. Noms définis localement
    locally_bound = _collect_locally_bound(region, setup_removed)

    # 5. Params = (used ∩ remonted) - locally_bound - self/cls/builtins
    params = (used_names & remonted_names) - locally_bound
    params -= {"self", "cls"}
    params -= set(dir(builtins))

    # 6. Ordonner
    return _order_params(params, assignments, index)

# ---------------------------------------------------------------------------
# RENDU
# ---------------------------------------------------------------------------

def _render_region_main(
    pattern: FunctionPattern,
    indent: str,
    call_prefix: str,
    helper_names: list[str],
    assignments: dict[int, list[str]],
    params_per_helper: dict[int, list[str]],
) -> list[str]:
    """
    Rend la fonction principale avec :
        - les setups partagés calculés 1×
        - les appels aux helpers avec paramètres
    """
    lines: list[str] = []
    lines.append(f"{indent}def {pattern.name}(self):")
    lines.append(f'{indent}{INDENT}"""Refactored {pattern.name}."""')

    for i, hname in enumerate(helper_names):
        # Injecter les setups attribués à cette région
        for setup_src in assignments.get(i, []):
            lines.append(f"{indent}{INDENT}{setup_src}")

        params = params_per_helper.get(i, [])
        args = ", ".join(params)
        call = f"{call_prefix}{hname}({args})"

        lines.append(f"{indent}{INDENT}if not {call}:")
        lines.append(f"{indent}{INDENT}{INDENT}return False")

    lines.append(f"{indent}{INDENT}return True")
    return lines

def _append_source_block(
    lines: list[str],
    source: str,
    indent: str,
) -> None:
    """Ajoute un bloc de code source (multi-lignes) ré-indenté."""
    for src_line in source.splitlines():
        if src_line.strip():
            lines.append(f"{indent}{INDENT}{src_line}")

def _render_one_region(
    region: Any,
    hname: str,
    index: int,
    pattern: FunctionPattern,
    indent: str,
    params: list[str],
    setup_removed: bool,
) -> list[str]:
    """
    Rend un helper `_check_N` pour une région.

    Args:
        params: paramètres à mettre dans la signature.
        setup_removed: True si le setup propre a été remonté dans la
            fonction principale (ne pas le réémettre ici).
    """
    lines: list[str] = []
    lines.append("")

    # Signature
    if params:
        params_str = ", ".join(params)
        lines.append(f"{indent}def {hname}(self, {params_str}):")
    else:
        lines.append(f"{indent}def {hname}(self):")

    lines.append(
        f'{indent}{INDENT}"""Region {index + 1} of {pattern.name}."""'
    )

    # Setup propre (si non remonté)
    if region.setup_source and not setup_removed:
        _append_source_block(lines, region.setup_source, indent)

    # Guards
    for guard in region.guards:
        lines.append(f"{indent}{INDENT}if {guard.test_src}:")
        lines.append(f"{indent}{INDENT}{INDENT}return {guard.return_src}")

    lines.append(f"{indent}{INDENT}return True")
    return lines
