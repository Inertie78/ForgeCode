# tools/system/auto_refactor/analyzer/regions.py

"""Détection du pattern "régions" (fallback #29-bis)."""

from __future__ import annotations

import ast
import builtins

from .constants import _MAX_GUARDS_PER_REGION
from .guards import _is_docstring, _is_guard, _is_setup_statement
from .models import Guard, Region


# ---------------------------------------------------------------------------
# EXTRACTION DE NOMS
# ---------------------------------------------------------------------------


def _extract_free_names(node: ast.AST) -> set[str]:
    """
    Retourne les noms libres (utilisés mais non définis) dans un node.

    Exclut les builtins Python.
    """
    stored: set[str] = set()
    loaded: set[str] = set()

    for child in ast.walk(node):
        if isinstance(child, ast.Name):
            if isinstance(child.ctx, ast.Store):
                stored.add(child.id)
            elif isinstance(child.ctx, ast.Load):
                loaded.add(child.id)

    builtins_names = set(dir(builtins))
    return (loaded - stored) - builtins_names


def _extract_bound_names(node: ast.AST) -> set[str]:
    """Retourne les noms définis (Store) dans un node."""
    bound: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            bound.add(child.id)
    return bound


# ---------------------------------------------------------------------------
# VÉRIFICATIONS DE RÉGION
# ---------------------------------------------------------------------------


def _is_self_contained(
    setup: ast.stmt | None,
    guards: list[Guard],
    previously_bound: set[str],
) -> bool:
    """
    Vérifie qu'une région est self-contained.

    Une région est self-contained si tous les noms qu'elle utilise
    sont définis localement, ou bien `self`/`cls`, ou des builtins,
    ou déjà liés par une région antérieure (previously_bound).

    Note dette #29-ter : accepter previously_bound autorise les
    régions dépendantes ; le rendu devra recalculer les variables
    nécessaires dans chaque helper.
    """
    bound_in_region: set[str] = set()
    if setup is not None:
        bound_in_region |= _extract_bound_names(setup)

    known = (
        bound_in_region
        | previously_bound
        | {"self", "cls"}
        | set(dir(builtins))
    )

    for g in guards:
        try:
            test_ast = ast.parse(g.test_src, mode="eval").body
        except SyntaxError:
            return False
        used = _extract_free_names(test_ast)
        if not used <= known:
            return False

    return True


# ---------------------------------------------------------------------------
# HÉRITAGE DES SETUPS (transitif)
# ---------------------------------------------------------------------------


def _used_names_in_region(
    setup_node: ast.stmt | None,
    guards: list[Guard],
) -> set[str]:
    """Noms utilisés par le setup propre ET/OU les guards d'une région."""
    used_names: set[str] = set()
    for g in guards:
        try:
            test_ast = ast.parse(g.test_src, mode="eval").body
        except SyntaxError:
            continue
        used_names |= _extract_free_names(test_ast)

    if setup_node is not None:
        used_names |= _extract_free_names(setup_node)

    return used_names


def _parse_setup_source(source: str) -> tuple[set[str], set[str]]:
    """Parse un setup source → (used, bound). Tolère les erreurs."""
    try:
        source_ast = ast.parse(source).body[0]
        return (
            _extract_free_names(source_ast),
            _extract_bound_names(source_ast),
        )
    except (SyntaxError, IndexError):
        return set(), set()


def _detect_inherited_setups(
    setup_node: ast.stmt | None,
    guards: list[Guard],
    own_bound: set[str],
    previously_bound_map: dict[str, str],
) -> list[str]:
    """
    Retourne la liste des setups hérités dont les noms sont utilisés
    par le setup propre ET/OU les guards, mais non définis localement.

    La propagation est TRANSITIVE.

    Returns:
        Liste de sources Python de setups hérités, dans l'ordre
        d'apparition originale (le plus ancien en premier).
    """
    used_names = _used_names_in_region(setup_node, guards)
    protected = own_bound | {"self", "cls"} | set(dir(builtins))
    missing = used_names - protected

    inherited_sources: list[str] = []
    seen_sources: set[str] = set()
    visited_names: set[str] = set()

    def _resolve(name: str) -> None:
        if name in visited_names:
            return
        visited_names.add(name)

        source = previously_bound_map.get(name)
        if source is None or source in seen_sources:
            return

        seen_sources.add(source)
        source_used, source_bound = _parse_setup_source(source)

        for dep_name in (
            source_used - source_bound - {"self", "cls"} - set(dir(builtins))
        ):
            _resolve(dep_name)

        if source not in inherited_sources:
            inherited_sources.append(source)

    for name in missing:
        _resolve(name)

    return inherited_sources


# ---------------------------------------------------------------------------
# HELPERS DE _detect_regions
# ---------------------------------------------------------------------------


def _skip_docstrings(body: list[ast.stmt], start: int) -> int:
    """Avance l'index tant que le statement courant est une docstring."""
    while start < len(body) and _is_docstring(body[start]):
        start += 1
    return start


def _consume_setup(
    body: list[ast.stmt],
    start: int,
) -> tuple[ast.stmt | None, str, int]:
    """
    Consomme un setup optionnel à l'index `start`.

    Returns:
        (setup_node, setup_source, nouvel_index)
        Si pas de setup, retourne (None, "", start).
    """
    if start >= len(body):
        return None, "", start
    stmt = body[start]
    if not _is_setup_statement(stmt):
        return None, "", start
    return stmt, ast.unparse(stmt), start + 1


def _consume_guards(
    body: list[ast.stmt],
    start: int,
) -> tuple[list[Guard], int]:
    """
    Consomme les guards consécutifs à partir de `start`,
    dans la limite `_MAX_GUARDS_PER_REGION`.

    Returns:
        (guards, nouvel_index)
    """
    guards: list[Guard] = []
    while start < len(body):
        if len(guards) >= _MAX_GUARDS_PER_REGION:
            break
        g = _is_guard(body[start])
        if g is None:
            break
        guards.append(g)
        start += 1
    return guards, start


def _register_region(
    regions: list[Region],
    setup_node: ast.stmt | None,
    setup_source: str,
    guards: list[Guard],
    previously_bound: set[str],
    previously_bound_map: dict[str, str],
) -> None:
    """
    Construit, enregistre la région et met à jour le map des noms liés.
    """
    own_bound: set[str] = set()
    if setup_node is not None:
        own_bound = _extract_bound_names(setup_node)

    inherited = _detect_inherited_setups(
        setup_node, guards, own_bound, previously_bound_map,
    )

    region = Region(
        setup_source=setup_source,
        guards=guards,
        inherited_setups=inherited,
    )
    regions.append(region)

    if setup_node is not None:
        bound_names = _extract_bound_names(setup_node)
        previously_bound |= bound_names
        for name in bound_names:
            previously_bound_map[name] = setup_source


# ---------------------------------------------------------------------------
# DÉTECTION DES RÉGIONS
# ---------------------------------------------------------------------------


def _detect_regions(
    body: list[ast.stmt],
) -> tuple[list[Region], int]:
    """
    Détecte des régions (setup + guards) dans le body.

    Contrairement à `_detect_guard_block`, on n'exige PAS que les guards
    soient strictement consécutifs au début. On accepte les setups
    interleaved, à condition que chaque région soit self-contained.

    Les setups des régions antérieures utilisés par une région sont
    enregistrés dans `region.inherited_setups`.

    Returns:
        (regions, consumed)
    """
    regions: list[Region] = []
    consumed = 0
    previously_bound: set[str] = set()
    previously_bound_map: dict[str, str] = {}

    consumed = _skip_docstrings(body, consumed)

    while consumed < len(body):
        setup_node, setup_source, next_idx = _consume_setup(body, consumed)

        guards, next_idx = _consume_guards(body, next_idx)

        if not guards:
            # Pas de guards → on rembobine le setup s'il avait été consommé
            if setup_node is not None:
                next_idx = consumed
            break

        if not _is_self_contained(setup_node, guards, previously_bound):
            if setup_node is not None:
                next_idx = consumed
            break

        _register_region(
            regions, setup_node, setup_source, guards,
            previously_bound, previously_bound_map,
        )
        consumed = next_idx
        consumed = _skip_docstrings(body, consumed)

    return regions, consumed
