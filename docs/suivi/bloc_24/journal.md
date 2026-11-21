# Bloc 24 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 24.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| 2026-11-21 | 1. pyproject.toml | ✅ terminé | hatchling, double entry point, extras préservés + ranking/memory/all |
| 2026-11-21 | 2. Versioning + CHANGELOG | ✅ terminé | version 0.8.6, LICENSE MIT, CHANGELOG Keep a Changelog |
| 2026-11-21 | 3. Build + INSTALL.md | ✅ terminé | wheel + sdist OK, twine check PASSED, INSTALL.md |

---

## Décisions prises en cours de route

- **Entry point double** : `forge` (historique) + `forgecode` (cible). `forge` sera déprécié au bloc 30.
- **Extras préservés** : `ollama`, `llama-cpp`, `vector`, `gpu` conservés en plus des nouveaux `ranking`, `memory`, `all`. Rétrocompatibilité stricte.
- **`requires-python = ">=3.11"`** maintenu (conflit bibliothèque non identifié avec 3.12).
- **`MANIFEST.in` non créé** : hatchling gère via `[tool.hatch.build.targets.*]`.
- **Version non changée au chantier 1** : `0.7.0` reste, le passage à `0.8.6` est l'objet du chantier 2.

---

## Blocages rencontrés

(vide)

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | ~8h |
| LOC ajoutées | — |
| Tests ajoutés | — |
| Commits | 5 |
