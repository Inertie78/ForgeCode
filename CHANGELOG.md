# Changelog

Toutes les modifications notables de ce projet sont documentées dans ce fichier.

Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/),
et ce projet adhère au [Semantic Versioning](https://semver.org/lang/fr/).

## [Unreleased]

## [0.8.6] — 2026-11-21

### Added

- Packaging moderne : `pyproject.toml` réécrit avec backend `hatchling`
- Entry points doubles : `forge` (historique) et `forgecode` (cible)
- Extras granulaires : `[semantic]`, `[memory]`, `[ranking]`, `[ollama]`,
  `[llama-cpp]`, `[vector]`, `[gpu]`, `[dev]`, `[all]`
- `LICENSE` MIT
- `CHANGELOG.md` (ce fichier)

### Changed

- Version source unique dans `src/forgecode/__init__.py`
- Passage de `setuptools` à `hatchling` comme backend de build

### Fixed

- Bug 1 (reviewer verdict) — voir `docs/suivi/bloc_15/journal.md`

## [0.8.5] — 2026-11-20

### Added

- CI GitHub Actions verte (pytest + pylint 10.00/10 + pyright 0 + xenon B)
- `make ci` et `TESTING.md`

### Changed

- Découpage des fonctions rank C pour xenon B

### Fixed

- Bug 1 (reviewer verdict) : `handle_review_step` reçoit le vrai `exec_ctx`,
  propagation dans `dispatcher.py` et `generic.py`, arrêt immédiat sur
  `review_rejected`, `_is_plan_successful` détecte review non approuvée

## [0.8.4] — 2026-11-19

### Added

- Bloc 15 : CI + qualité (pre-commit 8/8, docs de suivi)
- Makefile avec cibles `test`, `test-serial`, `ci`
- `TESTING.md`

### Changed

- Nettoyage du Makefile (doublons `test-serial`/`ci`)

---

[Unreleased]: https://github.com/inertie/forgecode/compare/v0.8.6...HEAD
[0.8.6]: https://github.com/inertie/forgecode/compare/v0.8.5...v0.8.6
[0.8.5]: https://github.com/inertie/forgecode/compare/v0.8.4...v0.8.5
[0.8.4]: https://github.com/inertie/forgecode/compare/v0.8.3...v0.8.4
