# ADR-006 : Injection du registre (pas de singleton importé)

**Statut** : Accepté (2026-12-12)

## Contexte

Un singleton `registry` importé (`from commands import registry`)
crée des **dépendances cachées** et rend les tests fragiles (état
partagé entre tests).

## Décision

`build_default_registry()` **retourne** un registre. Le registre est
**injecté** dans `tui_chat()` et `cli/app.py`. **Pas** de
`from commands import registry`.

## Justification

- **Testabilité** : `build_default_registry()` reproductible, ou
  `test_registry` custom injecté.
- **Découplage** : `tui_chat(registry=test_registry)` pour tests d'intégration.
- **Évite les cycles** : pas de singleton importé au module-load.

## Conséquences

- `tui_chat(..., registry=None)` (injectable).
- `cli/app.py` fait `build_default_registry(launch_tui=_launch_tui)`.
- **Pas de `@cache`** sur `build_default_registry` (conflit entre
  `launch_tui=None` et `launch_tui=f`).
